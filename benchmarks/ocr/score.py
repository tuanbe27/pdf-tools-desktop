"""Score a JSON dictionary of region IDs to OCR output. Python 3.10+, no dependencies."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parent


def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError(f"duplicate JSON key: {k}")
        result[k] = v
    return result


def read_json(path):
    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)


def load_reference():
    spec = read_json(ROOT / "expected.json")
    cases = spec["cases"]
    assert len(cases) == len({c["id"] for c in cases}) == 72
    for q in ("clear", "scan"):
        for p in ("1","2","3"):
            filtered = [c for c in cases if c["quality"]==q and c["page"]==int(p)]
            assert [c["zone"] for c in filtered] == spec["reading_order"][p]
            assert [(c["column"], c["row"], c["type"]) for c in filtered] == [
                (col, row, kind) for col in (1,2) for row in (1,2,3)
                for kind in ("text","formula")]
    for case in cases:
        assert case["expected"].strip()
        assert re.fullmatch(r"[MPA]0[1-6]-(text|formula)-(scan|clear)",case["id"])
        assert case["id"] == case["zone"] + "-" + case["quality"]
        assert case["image"] == "crops/" + case["id"] + ".png"
        assert (ROOT / case["image"]).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        x0,y0,x1,y1 = case["bbox_pt"]
        w,h = spec["size_pt"]
        assert 0 < x0 < x1 < w and 0 < y0 < y1 < h
    for name in ("source_pdf","scan_pdf"):
        assert spec[name] in ("01-phieu-luyen-tap.pdf","02-phieu-scan.pdf")
        assert (ROOT / spec[name]).read_bytes().startswith(b"%PDF-")
    ref = {c["id"]:c for c in cases}
    assert all(ref[c["zone"]+"-clear"]["expected"]==c["expected"] for c in cases)
    return ref


def text_norm(s):
    return " ".join(unicodedata.normalize("NFC",s).split())


def math_tokens(s):
    # Keep TeX command boundaries; do not collapse "\sin x" into "\sinx".
    return re.findall(r"\\(?:[a-zA-Z]+|.)|[0-9]+|\S",unicodedata.normalize("NFC",s))


def distance(a,b):
    """Levenshtein on NFC Unicode code points; space linear in the shorter side."""
    if len(a)<len(b):
        a,b=b,a
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]



GREEK = frozenset("ΩΔλµμπρωαβγθφσΣδζεηκνξοπτυχψΓΘΛΞΠΦΨ")
GREEK_COMMANDS = frozenset(
    "\\" + command for command in (
        "Omega Delta lambda mu pi rho omega alpha beta gamma theta varphi phi "
        "sigma Sigma delta zeta epsilon varepsilon eta kappa nu xi tau chi psi "
        "Gamma Theta Lambda Xi Pi Phi Psi"
    ).split()
)
SCRIPT_MARKS = frozenset("²³¹⁰⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
ERROR_GROUPS = (
    "greek", "superscript_subscript", "unit", "decimal", "whitespace",
    "vietnamese_diacritics", "other",
)
UNIT_WORDS = frozenset(
    "m cm mm km s ms h g kg K N W J Pa kPa Hz kHz V A mA Ω kΩ µm μm mol °C".split()
)
UNIT_RE = re.compile(
    r"(?<![^\W\d_])(?:J/\(kg·K\)|m/s[²³]?|km/h|m·s[⁻−][-¹²³]|°C|"
    + "|".join(re.escape(word) for word in sorted(UNIT_WORDS, key=lambda w: (-len(w), w)))
    + r")(?!\w)"
)
SPACING = frozenset((r"\,", r"\;", r"\!", r"\:", r"\quad", r"\qquad"))
DELIMITERS = frozenset(("(", ")", "[", "]", "|", r"\{", r"\}", r"\langle", r"\rangle", r"\vert"))
UNIT_BODY = re.compile(
    r"(?:m|cm|mm|km|s|ms|h|g|kg|K|N|W|J|Pa|kPa|Hz|kHz|V|A|mA|Ω|kΩ|µm|μm|mol|°C)"
    r"(?:/(?:m|s|h|kg|K)|\^[123]|\^\{[123]\})*"
)
STYLE_CONTAINERS = frozenset((r"\text", r"\mbox", r"\operatorname", r"\mathrm", r"\mathbf", r"\mathsf"))


def load_custom_reference(path):
    """Validate frozen structured manifests; also read the historical flat text dev file."""
    spec = read_json(path)
    if not isinstance(spec, dict) or not spec:
        raise ValueError("Reference must be a nonempty JSON object")
    if "cases" not in spec:
        if not all(isinstance(key, str) and isinstance(value, str) for key, value in spec.items()):
            raise ValueError("Unrecognized reference JSON schema")
        cases = []
        for key, value in spec.items():
            match = re.fullmatch(r"[A-Za-z0-9_-]+-(text|formula)-(clear|scan)", key)
            if not match:
                raise ValueError(f"Invalid reference ID: {key}")
            cases.append(dict(id=key, type=match[1], quality=match[2], expected=value))
    else:
        cases = spec["cases"]
        if not isinstance(cases, list) or not cases:
            raise ValueError("Reference cases must be a nonempty array")

    result = {}
    directory = path.parent.resolve()
    images = set()
    digests = set()
    for c in cases:
        if not isinstance(c, dict):
            raise ValueError("Each reference case must be an object")
        key, kind, quality, expected = (c.get(f) for f in ("id", "type", "quality", "expected"))
        if not (
            isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]+", key)
            and kind in ("text", "formula") and quality in ("clear", "scan")
            and key.endswith(f"-{kind}-{quality}")
            and isinstance(expected, str) and expected.strip()
        ):
            raise ValueError(f"Invalid reference case: {key!r}")
        if key in result:
            raise ValueError(f"Duplicate reference ID: {key}")
        if "cases" in spec:
            relative, digest = c.get("image"), c.get("sha256")
            if relative != f"crops/{key}.png" or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"Invalid reference image or SHA-256: {key}")
            actual_path = (directory / relative).resolve()
            if actual_path.parent != directory / "crops" or actual_path in images or digest in digests:
                raise ValueError(f"Unsafe path or duplicate image: {key}")
            images.add(actual_path)
            digests.add(digest)
            data = actual_path.read_bytes()
            if not data.startswith(b"\x89PNG\r\n\x1a\n") or sha256(data).hexdigest() != digest:
                raise ValueError(f"Reference image SHA-256/PNG mismatch: {key}")
        result[key] = c
    if "cases" in spec:
        observed = {p.resolve() for p in (directory / "crops").glob("*.png")}
        if observed != images:
            raise ValueError("Reference crop directory contains files outside the manifest")
        for key, c in result.items():
            stem, _, quality = key.rpartition("-")
            other = result.get(stem + "-" + ("scan" if quality == "clear" else "clear"))
            if other is not None and c["expected"] != other["expected"]:
                raise ValueError(f"Mismatched ground truth for paired reference images: {key}")
    return result


def wilson95(successes, n):
    """Return two-sided Wilson score bounds in percentage points."""
    if n <= 0 or not 0 <= successes <= n:
        raise ValueError("Wilson interval requires 0 <= successes <= n and n > 0")
    z = 1.959963984540054
    p = successes / n
    weight = 1 + z * z / n
    center = (p + z * z / (2 * n)) / weight
    half = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / weight
    return [round(100 * max(0.0, center - half), 4), round(100 * min(1.0, center + half), 4)]


def group_end(tokens, start):
    depth = 0
    for i in range(start, len(tokens)):
        if tokens[i] == "{":
            depth += 1
        elif tokens[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return None


def normalized_math(s):
    """Restricted TeX presentation normalization; no symbolic equivalence.

    Never strip styles around text or unknown semantic wrappers. Return the
    original token stream on an unbalanced brace expression.
    """
    # Preserve significant spaces inside explicit text containers; the strict
    # historical token score intentionally retains its original treatment.
    source = unicodedata.normalize("NFC", s)
    raw = []
    for match in re.finditer(r"\\(?:[a-zA-Z]+|.)|[0-9]+|\s+|\S", source):
        raw.append(match.group())
    j = 0
    while j < len(raw):
        if raw[j] in (r"\text", r"\mbox", r"\operatorname"):
            k = j + 1
            while k < len(raw) and raw[k].isspace():
                k += 1
            if k < len(raw) and raw[k] == "{" and (end := group_end(raw, k)) is not None:
                # Condense only repeated whitespace within the TeX text payload.
                raw[k + 1:end] = ["TEXT:" + re.sub(r"\s+", " ", "".join(raw[k+1:end]))]
                j = k + 2
        j += 1
    raw = [t for t in raw if not t.isspace()]
    depth = 0
    for tok in raw:
        depth += (tok == "{") - (tok == "}")
        if depth < 0:
            return ["RAW:" + source]
    if depth:
        return ["RAW:" + source]


    def unchanged():
        return ["RAW:" + source]

    # Reject unsupported text/macro syntax rather than risk erasing data.
    for i, tok in enumerate(raw):
        if tok in (r"\text", r"\mbox", r"\operatorname") and raw[i+1:i+2] != ["{"]:
            return unchanged()
    required_groups = {
        r"\frac": 2, r"\dfrac": 2, r"\tfrac": 2, r"\binom": 2, r"\sqrt": 1,
        r"\vec": 1, r"\overline": 1, r"\underline": 1, r"\hat": 1, r"\bar": 1,
        **dict.fromkeys(STYLE_CONTAINERS, 1),
    }
    no_args = frozenset(
        "\\" + cmd for cmd in (
            "times cdot pm mp div le leq ge geq neq ne approx equiv to rightarrow "
            "infty in notin subset superset cup cap sin cos tan cot log ln exp max min lim "
            "int iint iiint oint sum prod partial nabla circ lbrace rbrace lvert rvert "
            "vert lVert rVert Vert langle rangle ldots cdots"
        ).split()
    )
    depth = 0
    paired = []
    for i, tok in enumerate(raw):
        if tok == "{":
            depth += 1
        elif tok == "}":
            if depth in paired:
                return unchanged()
            depth -= 1
        elif tok in (r"\left", r"\right"):
            if i + 1 >= len(raw) or raw[i+1] not in DELIMITERS:
                return unchanged()
            if tok == r"\left":
                paired.append(depth)
            elif not paired or paired.pop() != depth:
                return unchanged()
        elif tok in ("^", "_"):
            argument = raw[i+1] if i + 1 < len(raw) else ""
            if argument not in GREEK_COMMANDS and argument != "{" and not re.fullmatch(r"[A-Za-z0-9]", argument):
                return unchanged()
        elif tok in required_groups:
            start = i + 1
            for _ in range(required_groups[tok]):
                if raw[start:start+1] != ["{"] or (end := group_end(raw, start)) is None:
                    return unchanged()
                start = end + 1
        elif (
            tok.startswith("\\") and tok not in SPACING and tok not in no_args
            and tok not in GREEK_COMMANDS and tok not in DELIMITERS
            and tok not in (r"\%", r"\#", r"\_", r"\&")
        ):
            # Commands outside this allowlist are mirrored unchanged. We cannot
            # know their argument grammar or whether a space belongs to one.
            return unchanged()
    if paired:
        return unchanged()


    def size_free(tokens):
        result = []
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok in STYLE_CONTAINERS and tokens[i+1:i+2] == ["{"]:
                j = group_end(tokens, i + 1)
                body = tokens[i+2:j]
                # Known units only; preserve font/style in variable and vector notation.
                if (
                    tok == r"\mathrm" and UNIT_BODY.fullmatch("".join("Ω" if t == r"\Omega" else t for t in body))
                    and (prev := next((t for t in reversed(result) if t not in SPACING), ""))
                    and re.fullmatch(r"[0-9]+", prev)
                    and (j + 1 == len(tokens) or not re.fullmatch(r"[A-Za-z0-9]+", tokens[j + 1]))
                ):
                    result.extend(body)
                else:
                    result.extend(tokens[i:j+1])
                i = j + 1
                continue
            if tok in SPACING or (tok in (r"\left", r"\right") and tokens[i+1:i+2] and tokens[i+1] in DELIMITERS):
                i += 1
                continue
            # A one-token argument to ^/_ has the same scope with or without braces.
            # A digit *run* is one scorer token but multiple TeX tokens: never unbrace it.
            if (
                tok in ("^", "_") and tokens[i+1:i+2] == ["{"]
                and tokens[i+3:i+4] == ["}"]
                and (re.fullmatch(r"[A-Za-z0-9]", tokens[i+2]) or tokens[i+2] in GREEK_COMMANDS)
            ):
                result.extend((tok, tokens[i+2]))
                i += 4
                continue
            result.append(tok)
            i += 1
        return result

    result = size_free(raw)
    # One brace pair wrapping the entire expression is presentation-only outside
    # environments and macros with local/grouping effects.
    while (
        result[:1] == ["{"] and group_end(result, 0) == len(result) - 1
        and not any(t.startswith("\\") and t not in GREEK_COMMANDS
                    and t not in (r"\frac", r"\sqrt", r"\cdot", r"\times", r"\pm", r"\sin", r"\cos")
                    for t in result)
    ):
        result = result[1:-1]
    return result


def aligned_changes(expected, actual):
    """Yield one deterministic minimum-edit alignment's changed offset pairs."""
    n, m = len(expected), len(actual)
    costs = [list(range(m + 1))]
    for i, a in enumerate(expected, 1):
        prev = costs[-1]
        here = [i]
        for j, b in enumerate(actual, 1):
            here.append(min(prev[j] + 1, here[j - 1] + 1, prev[j - 1] + (a != b)))
        costs.append(here)
    while n or m:
        v = costs[n][m]
        if n and m and v == costs[n - 1][m - 1] + (expected[n - 1] != actual[m - 1]):
            if expected[n - 1] != actual[m - 1]:
                yield n - 1, m - 1
            n, m = n - 1, m - 1
        elif n and v == costs[n - 1][m] + 1:
            yield n - 1, None
            n -= 1
        else:
            yield None, m - 1
            m -= 1


def vietnamese_base(char):
    base = "".join(c for c in unicodedata.normalize("NFD", char) if not unicodedata.combining(c))
    return base.replace("đ", "d").replace("Đ", "D")


def features(values, kind):
    """Map comparable tokens/codepoints to the notation categories they occupy."""
    f = [set() for _ in values]
    for i, char in enumerate(values):
        if char in GREEK or char in GREEK_COMMANDS:
            f[i].add("greek")
        if char in SCRIPT_MARKS or (kind == "formula" and char in ("^", "_")):
            f[i].add("superscript_subscript")
        if char == " ":
            f[i].add("whitespace")
    if kind == "formula":
        for i, tok in enumerate(values[:-1]):
            if tok in ("^", "_"):
                stop = group_end(values, i + 1) if values[i + 1] == "{" else i + 1
                if stop is not None:
                    for j in range(i + 1, stop + 1):
                        f[j].add("superscript_subscript")
    joined = "".join(values)
    for pattern, label in ((UNIT_RE, "unit"), (re.compile(r"(?<=\d)(?:\{,\}|[,.])(?=\d)"), "decimal")):
        spans = [m.span() for m in pattern.finditer(joined)]
        offset = 0
        for ix, tok in enumerate(values):
            if any(lo < offset + len(tok) and hi > offset for lo, hi in spans):
                f[ix].add(label)
            offset += len(tok)
    return f


def error_groups(expected, actual, kind):
    """Best-effort multi-label diagnostics; do not use to change exact scoring."""
    if len(expected) * len(actual) > 250_000:
        return ["other"]  # keep diagnostic memory bounded on abnormal input
    exp, act = features(expected, kind), features(actual, kind)
    labels = set()
    for i, j in aligned_changes(expected, actual):
        a = expected[i] if i is not None else ""
        b = actual[j] if j is not None else ""
        change = (exp[i] if i is not None else set()) | (act[j] if j is not None else set())
        if kind == "text" and a and b and vietnamese_base(a) == vietnamese_base(b):
            if a != vietnamese_base(a) or b != vietnamese_base(b):
                change.add("vietnamese_diacritics")
        labels.update(change or {"other"})
    return sorted(labels)



def score(reference, predictions, kind):
    if not isinstance(predictions, dict):
        raise ValueError("Expected JSON object id -> string")
    unknown = predictions.keys() - reference.keys()
    if unknown:
        raise ValueError(f"Unknown IDs: {sorted(unknown)}")
    if not all(type(v) is str or v is None for v in predictions.values()):
        raise ValueError("Predictions must be strings or null")
    report = {"version": "gon-ocr-2", "scope": kind, "groups": {}, "cases": []}
    for key, case in reference.items():
        t, q = case["type"], case["quality"]
        if kind != "all" and t != kind:
            continue
        group = report["groups"].setdefault(t + "/" + q, {
            "n": 0, "exact": 0, "wrong": 0, "empty": 0, "missing": 0,
            "error_groups": dict.fromkeys(ERROR_GROUPS, 0),
            "normalized_error_groups": dict.fromkeys(ERROR_GROUPS, 0),
        })
        truth = case["expected"]
        raw = predictions.get(key) or ""
        fn = text_norm if t == "text" else math_tokens
        expected, actual = fn(truth), fn(raw)
        status = ("missing" if key not in predictions else "empty" if not actual else
                  "exact" if expected == actual else "wrong")
        row = {"id": key, "status": status, "expected": truth, "actual": predictions.get(key)}
        group["n"] += 1
        group[status] += 1
        if t == "text":
            row["edits"] = distance(expected, actual)
            row["chars"] = len(expected)
            for field in ("edits", "chars"):
                group[field] = group.get(field, 0) + row[field]
        else:
            norm_expected, norm_actual = normalized_math(truth), normalized_math(raw)
            row["normalized_exact"] = bool(actual) and norm_expected == norm_actual
            group["normalized_exact"] = group.get("normalized_exact", 0) + int(row["normalized_exact"])
        row["error_groups"] = error_groups(expected, actual, t) if status != "exact" else []
        row["normalized_error_groups"] = (
            error_groups(norm_expected, norm_actual, t) if not row["normalized_exact"] else []
        ) if t == "formula" else row["error_groups"]
        for table in ("error_groups", "normalized_error_groups"):
            for label in row[table]:
                group[table][label] += 1
        report["cases"].append(row)
    for group in report["groups"].values():
        group["exact_pct"] = round(100 * group["exact"] / group["n"], 4)
        group["exact_wilson95_pct"] = wilson95(group["exact"], group["n"])
        if "normalized_exact" in group:
            group["normalized_exact_pct"] = round(100 * group["normalized_exact"] / group["n"], 4)
            group["normalized_wilson95_pct"] = wilson95(group["normalized_exact"], group["n"])
        if "chars" in group:
            group["cer_pct"] = round(100 * group["edits"] / group["chars"], 4)
    return report




def manifest_self_test():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix="gon-ocr-score-") as folder:
        root = Path(folder)
        directory = root / "crops"
        directory.mkdir()
        key = "TEST-text-clear"
        image = directory / (key + ".png")
        content = (ROOT / "crops" / "M01-text-clear.png").read_bytes()
        image.write_bytes(content)
        path = root / "expected.json"
        case = {
            "id": key, "type": "text", "quality": "clear", "expected": "Mẫu đối chứng",
            "image": "crops/" + key + ".png", "sha256": sha256(content).hexdigest(),
        }
        path.write_text(json.dumps({"cases": [case]}), encoding="utf-8")
        assert list(load_custom_reference(path)) == [key]
        extra = directory / "extra.png"
        extra.write_bytes(content)
        for wrong in (extra, image):
            if wrong == image:
                extra.unlink()
                image.write_bytes(content + b"changed")
            try:
                load_custom_reference(path)
            except ValueError:
                pass
            else:
                raise AssertionError("Image outside the lock was accepted")



def self_test(ref):
    if not __debug__:
        raise ValueError("Do not use Python -O: assertions are required")
    assert distance("kitten","sitting")==3
    assert distance("","khó")==3
    assert text_norm(" ấ  \n  b ")=="ấ b"
    assert math_tokens(r"\sin x")!=math_tokens(r"\sinx")
    assert math_tokens(r"x ^ {2}") == math_tokens("x^{2}")
    assert math_tokens(r"x^2") != math_tokens("x^{2}")
    perfect = {key:c["expected"] for key,c in ref.items()}
    groups=score(ref,perfect,"all")["groups"]
    assert len(groups)==4 and all(g["exact"]==g["n"]==18 for g in groups.values())
    del perfect["A01-formula-clear"]
    perfect["A02-formula-clear"] = None
    perfect["A03-formula-clear"] = "x"
    perfect["M01-text-scan"] += "!"
    groups=score(ref,perfect,"all")["groups"]
    assert groups["text/scan"]["edits"]==1
    assert all(groups["formula/clear"][k]==1 for k in ("wrong","missing","empty"))
    assert groups["formula/clear"]["exact"]==15
    assert score(ref,{},"text")["groups"]["text/clear"]["cer_pct"]==100
    for invalid in ({"other":""},{"M01-text-clear":4}):
        try:
            score(ref,invalid,"text")
        except ValueError:
            pass
        else:
            raise AssertionError("Malformed predictions accepted")

    assert wilson95(0, 10) == [0.0, 27.7533]
    assert wilson95(10, 10) == [72.2467, 100.0]
    assert wilson95(50, 100) == [40.3832, 59.6168]
    equal = (
        (r"\left(x^{2}\right)\quad +\! y", r"(x^2)+y"),
        (r"30\,\mathrm{k\Omega}", r"30k\Omega"),  # checked below with Ω text unit
        (r"30\,\mathrm{km}", r"30km"),
        (r"{{x}}", r"x"),
        (r"\alpha_{i}", r"\alpha_i"),
    )
    for a, b in equal:
        assert normalized_math(a) == normalized_math(b), (a, b)
    assert normalized_math(r"30\mathrm{kΩ}") == normalized_math(r"30kΩ")
    for a, b in (
        (r"\sin x", r"\sinx"),
        (r"x^{12}", r"x^12"),
        (r"{ab}^2", r"ab^2"),
        (r"\frac{1}{2}", r"\frac{2}{1}"),
        (r"\mathrm{I}", r"I"),
        (r"\mathbf{v}", r"v"),
        (r"\vec{v}", r"v"),
        (r"\overline{U}", r"U"),
        (r"\text{a b}", r"\text{ab}"),
        (r"1{,}96", r"1.96"),
        (r"\Omega", r"O"),
        (r"{x", r"x"),
        (r"\left(x)", r"(x)"),
        (r"\left({x\right)}", r"(x)"),
        (r"x^\!2", r"x^2"),
        (r"\text a b", r"\text ab"),
        (r"\frac{a}\!{b}", r"\frac{a}{b}"),
    ):
        assert normalized_math(a) != normalized_math(b), (a, b)
    for expected, actual, label in (
        ("30 Ω", "30 ©", "greek"),
        ("m/s²", "m/s°", "superscript_subscript"),
        ("30 µm", "30 um", "unit"),
        ("3,5", "3.5", "decimal"),
        ("nhiều", "nhiêu", "vietnamese_diacritics"),
        ("nhiều lần", "nhiềulần", "whitespace"),
    ):
        assert label in error_groups(expected, actual, "text"), (expected, actual, label)
    assert "decimal" in error_groups(math_tokens(r"1{,}96"), math_tokens("1.96"), "formula")
    print("Reference and scorer checks passed (72 inputs; synthetic controls only, not OCR).")



def main():
    # Redirecting stdout on Windows must not corrupt UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", nargs="?", type=Path)
    parser.add_argument("--kind", choices=["text", "formula", "all"], default="all")
    parser.add_argument("--expected", type=Path, help="Manifest; default is the original dev set")
    parser.add_argument("--verify-reference", action="store_true", help="Validate reference manifest and linked PNG checksums without inference")
    parser.add_argument("--out", type=Path, help="New JSON report; refuses overwrite")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Do not use Python -O: assertions are required")
    expected_path = args.expected if args.expected is not None else ROOT / "expected.json"
    ref = load_reference() if args.expected is None else load_custom_reference(expected_path)
    if args.self_test:
        self_test(load_reference())
        manifest_self_test()
    if args.verify_reference:
        print(json.dumps({
            "verified_cases": len(ref),
            "png_hashes_verified": sum("sha256" in c for c in ref.values()),
            "expected_sha256": sha256(expected_path.read_bytes()).hexdigest(),
        }, indent=2))
    if args.predictions is None:
        if not args.self_test and not args.verify_reference:
            parser.error("Supply predictions.json or use --self-test/--verify-reference")
        return
    report = score(ref, read_json(args.predictions), args.kind)
    report["expected_sha256"] = sha256(expected_path.read_bytes()).hexdigest()
    report["predictions_sha256"] = sha256(args.predictions.read_bytes()).hexdigest()
    print(json.dumps(report["groups"], indent=2))
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
            f.write("\n")


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError) as error:
        sys.exit(str(error))
