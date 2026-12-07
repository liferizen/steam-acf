def tokenize_vdf(text):
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        if ch in "{}":
            tokens.append(ch)
            i += 1
            continue
        if ch == '"':
            i += 1
            buf = []
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    nxt = text[i + 1]
                    if nxt == "n":
                        buf.append("\n")
                    elif nxt == "t":
                        buf.append("\t")
                    else:
                        buf.append(nxt)
                    i += 2
                else:
                    buf.append(text[i])
                    i += 1
            i += 1
            tokens.append(("S", "".join(buf)))
            continue
        start = i
        while i < n and text[i] not in ' \t\r\n{}"':
            i += 1
        tokens.append(("S", text[start:i]))
    return tokens


def parse_vdf(text):
    tokens = tokenize_vdf(text)
    pos = [0]

    def parse_map():
        out = {}
        while pos[0] < len(tokens):
            tk = tokens[pos[0]]
            if tk == "}":
                pos[0] += 1
                return out
            if not isinstance(tk, tuple):
                pos[0] += 1
                continue
            key = tk[1]
            pos[0] += 1
            if pos[0] >= len(tokens):
                break
            nxt = tokens[pos[0]]
            if nxt == "{":
                pos[0] += 1
                val = parse_map()
            elif isinstance(nxt, tuple):
                pos[0] += 1
                val = nxt[1]
            else:
                val = ""
            if key in out and isinstance(out[key], dict) and isinstance(val, dict):
                out[key].update(val)
            else:
                out[key] = val
        return out

    return parse_map()
