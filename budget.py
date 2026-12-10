"""Control de gasto. Estimación local: la fuente de verdad es siempre la consola de Anthropic."""
import config
from store import DATA, read_json, write_json

PATH = DATA / 'budget.json'
# Consumo previo (4 consultas con Haiku 4.5 antes de esta versión), estimado con holgura.
INITIAL = {'gastado_usd': 0.25, 'ajuste_manual_usd': 0.0, 'llamadas_total': 0, 'tokens_entrada': 0, 'tokens_salida': 0,
           'dias': {}, 'historial': [], 'nota': 'gastado_usd arranca en 0.25 como estimación de las 4 consultas previas. '
           'Si la consola de Anthropic muestra otro total, sumá la diferencia en ajuste_manual_usd.'}


class BudgetBlocked(RuntimeError):
    pass


def load():
    b = read_json(PATH)
    if b is None:
        b = dict(INITIAL, dias={}, historial=[])
    return b


def save(b): write_json(PATH, b)


def price(model):
    if model not in config.PRICES:
        raise BudgetBlocked(f'Modelo sin tarifa verificada: {model}. Agregarlo a config.PRICES antes de usarlo.')
    return config.PRICES[model]


def cost(model, tokens_in, tokens_out):
    pin, pout = price(model)
    return (tokens_in * pin + tokens_out * pout) / 1_000_000


def estimate_tokens(text): return int(len(text) / 2.8) + 50   # conservador para español


def spent(b): return b['gastado_usd'] + b.get('ajuste_manual_usd', 0.0)


def remaining(b): return config.BUDGET_TOTAL_USD - config.BUDGET_RESERVE_USD - spent(b)


class Guard:
    """Una instancia por ejecución. check() bloquea ANTES de pagar; record() registra DESPUÉS."""
    def __init__(self, day, path=None):
        self.day, self.calls_run = day, 0
        self.b = load()

    def check(self, model, prompt_text, max_tokens):
        est_in = estimate_tokens(prompt_text)
        if est_in > config.MAX_INPUT_TOKENS_PER_CALL:
            raise BudgetBlocked(f'Entrada estimada de {est_in} tokens supera el tope de {config.MAX_INPUT_TOKENS_PER_CALL}.')
        if est_in > 100_000:
            raise BudgetBlocked('Prompt sobre 100K tokens: cambia la tarifa.')
        worst = cost(model, est_in, max_tokens)          # peor caso: se usa todo max_tokens
        if self.calls_run >= config.MAX_CALLS_PER_RUN:
            raise BudgetBlocked(f'Máximo de {config.MAX_CALLS_PER_RUN} consultas por ejecución.')
        if self.b['dias'].get(self.day, {}).get('llamadas', 0) >= config.MAX_CALLS_PER_DAY:
            raise BudgetBlocked(f'Máximo de {config.MAX_CALLS_PER_DAY} consultas por día.')
        if worst > remaining(self.b):
            raise BudgetBlocked(f'Presupuesto: peor caso USD {worst:.4f} > disponible USD {remaining(self.b):.4f}.')
        return est_in

    def record(self, model, mode, stage, tokens_in, tokens_out):
        c = cost(model, tokens_in, tokens_out)
        b = self.b
        b['gastado_usd'] = round(b['gastado_usd'] + c, 6)
        b['llamadas_total'] += 1
        b['tokens_entrada'] += tokens_in
        b['tokens_salida'] += tokens_out
        d = b['dias'].setdefault(self.day, {'llamadas': 0, 'usd': 0.0})
        d['llamadas'] += 1
        d['usd'] = round(d['usd'] + c, 6)
        b['historial'] = (b['historial'] + [{'dia': self.day, 'modo': mode, 'etapa': stage, 'modelo': model,
                                             'entrada': tokens_in, 'salida': tokens_out, 'usd': round(c, 6)}])[-120:]
        self.calls_run += 1
        save(b)   # se guarda en el acto: si el proceso muere después, el gasto igual quedó asentado
        return c
