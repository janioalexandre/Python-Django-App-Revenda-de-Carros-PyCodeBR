import logging
from functools import cache

import anthropic
from django.conf import settings

logger = logging.getLogger(__name__)


@cache
def _get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def _clean_ai_text(text: str) -> str:
    """Normalize AI text by removing stray leading/trailing quotes and trimming whitespace.

    Handles straight and smart quotes, and removes multiple leading quote characters
    that sometimes appear at the start of the generation.
    """
    if not text:
        return text
    t = text.strip()
    # Common quote characters that might wrap or lead the content
    quotes = {'"', "'", '“', '”', '‘', '’', '«', '»', '`'}
    # If wrapped in matching quotes, strip them once
    if len(t) >= 2 and t[0] in quotes and t[-1] in quotes:
        t = t[1:-1].strip()
    # Also remove any repeated leading quote characters
    while t and t[0] in quotes:
        t = t[1:].lstrip()
    return t


def get_car_ai_bio(model, brand, year):
    if not settings.ANTHROPIC_API_KEY:
        logger.warning('ANTHROPIC_API_KEY não configurada: descrição do carro não gerada')
        return None

    message = '''
    Me mostre uma descrição de venda para o carro {} {} {} em apenas 250 caracteres. Fale coisas específicas desse modelo.
    Descreva especificações técnicas desse modelo de carro.
    Responda somente com o texto da descrição, em português, sem título, sem aspas e sem formatação Markdown.
    '''
    message = message.format(brand, model, year).strip()

    response = _get_client().beta.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=4096,
        # Tarefa simples: esforço baixo deixa a resposta mais rápida e barata
        output_config={'effort': 'low'},
        # Se o modelo recusar o pedido, a API tenta de novo com outro modelo
        betas=['server-side-fallback-2026-07-01'],
        fallbacks='default',
        messages=[
            {
                'role': 'user',
                'content': message,
            }
        ],
    )

    if response.stop_reason == 'refusal':
        logger.warning('A IA recusou gerar a descrição do carro %s %s %s', brand, model, year)
        return None

    raw = ''.join(block.text for block in response.content if block.type == 'text')
    return _clean_ai_text(raw)
