# Dollars per million tokens: (input, output)
PRICES = {
    "large": (3.00, 15.00),
    "mini": (0.15, 0.60),
}


def cost_usd(model, completion):
    into, out = PRICES[model]
    return (completion.input_tokens * into + completion.output_tokens * out) / 1_000_000
