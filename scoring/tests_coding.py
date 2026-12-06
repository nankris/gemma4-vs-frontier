import math
def approx(a, b, t=1e-4): return abs(a - b) <= t
TESTS = {
"wilson_ci": [
 lambda f: all(approx(x, y) for x, y in zip(f(5, 10), (0.236593, 0.763407))),
 lambda f: all(approx(x, y) for x, y in zip(f(0, 10), (0.0, 0.277533))),
 lambda f: all(approx(x, y) for x, y in zip(f(10, 10), (0.722467, 1.0))),
 lambda f: f(0, 0) == (0.0, 1.0),
 lambda f: all(approx(x, y) for x, y in zip(f(81, 100, 2.576), (0.690964, 0.890454))),
 lambda f: _raises(lambda: f(11, 10)), lambda f: _raises(lambda: f(-1, 5)),
],
"parse_duration": [
 lambda f: f("1h30m") == 5400, lambda f: f("45s") == 45, lambda f: f(" 2m5s ") == 125,
 lambda f: f("3H") == 10800, lambda f: f("1h0m10s") == 3610,
 lambda f: _raises(lambda: f("")), lambda f: _raises(lambda: f("h")), lambda f: _raises(lambda: f("5")),
 lambda f: _raises(lambda: f("1x")), lambda f: _raises(lambda: f("5m1h")), lambda f: _raises(lambda: f("1m2m")),
],
"merge_intervals": [
 lambda f: f([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]],
 lambda f: f([[1,3],[3,5]]) == [[1,5]], lambda f: f([[1,2],[3,4]]) == [[1,2],[3,4]],
 lambda f: f([]) == [], lambda f: f([[5,7],[1,2],[2,4]]) == [[1,4],[5,7]],
 lambda f: f([[1,10],[2,3]]) == [[1,10]],
 lambda f: (lambda x: (f(x), x == [[3,4],[1,2]])[1])([[3,4],[1,2]]),
],
"rankdata": [
 lambda f: f([10, 20, 30]) == [1.0, 2.0, 3.0], lambda f: f([3, 1, 2]) == [3.0, 1.0, 2.0],
 lambda f: f([1, 2, 2, 3]) == [1.0, 2.5, 2.5, 4.0], lambda f: f([]) == [],
 lambda f: f([5, 5, 5]) == [2.0, 2.0, 2.0], lambda f: f([0.5, -1, 0.5, 7, -1]) == [3.5, 1.5, 3.5, 5.0, 1.5],
],
"find_leaks": [
 lambda f: f("I reran 125b and 035b, then 125b again.") == ["125b", "035b"],
 lambda f: f("Qwen3-8B on an L4 beat 125 and 125bc and a100b.") == [],
 lambda f: f("As in experiment 118, the file /tmp/idx/a.json, was wrong.") == ["experiment 118", "/tmp/idx/a.json"],
 lambda f: f("see (~/runs/x.csv) and `/tmp/a b`") == ["~/runs/x.csv", "/tmp/a"],
 lambda f: f("Path: /home/dev/r/summary.json; then 207c.") == ["/home/dev/r/summary.json", "207c"],
 lambda f: f("experiment 7 and experiment 12345 are not ids") == [],
],
}
def _raises(fn):
    try: fn()
    except ValueError: return True
    except Exception: return False
    return False
