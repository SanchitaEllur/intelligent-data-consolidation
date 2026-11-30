"""Reproduce baseline benchmark and operational measurements in a clean in-memory run."""
from master import golden, resolve
from matching import benchmark, evidence, scores, split_train
from records import ATTRS, generate


def main():
    frame, truth = generate()
    pairs = evidence(frame)
    model, _, test = split_train(pairs, truth)
    scored = scores(pairs, model)
    results, missed, total = benchmark(scored, truth, test, .95)
    routed, clusters = resolve(frame,scored,{},"ML",.5,.95)
    masters, _ = golden(frame,clusters)
    print(results.to_string(index=False))
    print(f"Test pairs {total}, blocking misses {missed}, candidates {len(pairs)}")
    print(f"Golden records {len(masters)}, reduction {1-len(masters)/len(frame):.1%}, open reviews {sum(routed.Status=='Review')}")
    print(f"Completeness source {frame[ATTRS].ne('').mean().mean():.2%}, golden {masters[ATTRS].ne('').mean().mean():.2%}")
    print("Mixed-ground-truth clusters:", sum(len({truth[i] for i in c})>1 for c in clusters))


if __name__ == "__main__":
    main()
