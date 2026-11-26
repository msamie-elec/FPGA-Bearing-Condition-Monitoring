"""Independent integer scoreboard vectors for the fixed 8->16->8->2 wrapper.

No DUT code or exported inference helper is imported. The generated fixture is
engineering stimulus, not a trained classifier or diagnostic accuracy evidence.
"""
from pathlib import Path
import argparse
import json
import random


def signed32(value):
    value &= 0xFFFFFFFF
    return value - (1 << 32) if value & (1 << 31) else value


def reference(features, weights, biases, shift):
    activations = list(features)
    for layer, width in enumerate((16, 8, 2)):
        result = []
        for neuron in range(width):
            total = sum(x * weights[layer * 1024 + neuron * 32 + i]
                        for i, x in enumerate(activations))
            total = signed32(total + biases[layer * 32 + neuron])
            quantized = max(-128, min(127, total >> shift))
            result.append(max(0, quantized) if layer < 2 else quantized)
        activations = result
    winner = 0 if activations[0] >= activations[1] else 1
    return activations, winner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/axi'))
    parser.add_argument('--seed', type=int, default=20261126)
    parser.add_argument('--count', type=int, default=4096)
    args = parser.parse_args()
    if args.count < 4096 or args.count % 4:
        parser.error('count must be a multiple of four and at least 4096')
    args.output.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    per_model = args.count // 4
    shifts = (0, 3, 5, 7)
    weights_all, biases_all, vectors_all = [], [], []
    for model, shift in enumerate(shifts):
        weights = [rng.randrange(-8, 9) for _ in range(4096)]
        biases = [rng.randrange(-512, 513) for _ in range(128)]
        if model == 0:
            # Identical final neurons exercise lowest-index tie handling.
            for feature in range(8):
                weights[2048 + 32 + feature] = weights[2048 + feature]
            biases[65] = biases[64]
        if model == 3:
            # Signed INT32 addition wrap and final clipping boundaries.
            biases[64], biases[65] = 0x7FFFFFFF, -0x80000000
        vectors = [[0] * 8, [127] * 8, [-128] * 8,
                   [-128, 127, -1, 0, 1, 2, -2, 64]]
        vectors += [[rng.randrange(-128, 128) for _ in range(8)]
                    for _ in range(per_model - len(vectors))]
        weights_all += weights
        biases_all += biases
        for sample in vectors:
            logits, winner = reference(sample, weights, biases, shift)
            packed_features = sum((x & 255) << (i * 8) for i, x in enumerate(sample))
            packed_logits = (logits[0] & 255) | ((logits[1] & 255) << 8)
            vectors_all.append((packed_features << 17) | (packed_logits << 1) | winner)
    for name, values, digits, mask in (
        ('weights', weights_all, 2, 255), ('biases', biases_all, 8, 0xFFFFFFFF),
        ('vectors', vectors_all, 21, (1 << 81) - 1),
    ):
        (args.output / f'{name}.hex').write_text(
            ''.join(f'{value & mask:0{digits}x}\n' for value in values), encoding='ascii')
    metadata = {'seed': args.seed, 'cases': args.count, 'models': 4,
                'cases_per_model': per_model, 'shifts': shifts,
                'purpose': 'synthetic engineering parity fixtures; not diagnostic accuracy'}
    (args.output / 'vectors.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(f'AXI GOLDEN: seed={args.seed}, cases={args.count}, models=4, exact signed logits')


if __name__ == '__main__':
    main()
