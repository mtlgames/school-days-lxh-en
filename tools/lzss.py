"""LZSS packer for .zpk/.spc: Okumura's lzss.c (binary search trees) with a zero-filled ring, the game's own packer.
The tree decides which of several equal matches wins, so keep it as it is: the output is byte-identical."""
import struct

N, F, T = 4096, 18, 2


def pack(data):
    if not data:
        return struct.pack("<I", 0)
    text = bytearray(N + F - 1)
    left, right, dad = [N] * (N + 1), [N] * (N + 257), [N] * (N + 1)
    match_len = match_pos = 0

    def insert(r):
        nonlocal match_len, match_pos
        cmp, key, p = 1, text[r:r + F], N + 1 + text[r]
        right[r] = left[r] = N
        match_len = 0
        while True:
            side = right if cmp >= 0 else left
            if side[p] == N:
                side[p] = r
                dad[r] = p
                return
            p = side[p]
            for i in range(1, F):
                cmp = key[i] - text[p + i]
                if cmp:
                    break
            else:
                i = F
            if i > match_len:
                match_pos, match_len = p, i
                if i == F:
                    break
        dad[r], left[r], right[r] = dad[p], left[p], right[p]
        dad[left[p]] = dad[right[p]] = r
        if right[dad[p]] == p:
            right[dad[p]] = r
        else:
            left[dad[p]] = r
        dad[p] = N

    def delete(p):
        if dad[p] == N:
            return
        if right[p] == N:
            q = left[p]
        elif left[p] == N:
            q = right[p]
        else:
            q = left[p]
            if right[q] != N:
                while right[q] != N:
                    q = right[q]
                right[dad[q]] = left[q]
                dad[left[q]] = dad[q]
                left[q] = left[p]
                dad[left[p]] = q
            right[q] = right[p]
            dad[right[p]] = q
        dad[q] = dad[p]
        if right[dad[p]] == p:
            right[dad[p]] = q
        else:
            left[dad[p]] = q
        dad[p] = N

    out = bytearray(struct.pack("<I", len(data)))
    s, r, pos = 0, N - F, min(F, len(data))
    ahead = pos
    text[r:r + ahead] = data[:ahead]
    for i in range(1, F + 1):
        insert(r - i)
    insert(r)
    group, mask = bytearray(1), 1
    while ahead:
        size = min(match_len, ahead)
        if size <= T:
            size = 1
            group[0] |= mask
            group.append(text[r])
        else:
            group += bytes((match_pos & 0xFF, match_pos >> 4 & 0xF0 | size - T - 1))
        mask <<= 1
        if mask == 0x100:
            out += group
            group, mask = bytearray(1), 1
        for _ in range(size):
            delete(s)
            if pos < len(data):
                text[s] = data[pos]
                if s < F - 1:
                    text[s + N] = data[pos]
                pos += 1
            else:
                ahead -= 1
            s, r = s + 1 & N - 1, r + 1 & N - 1
            if ahead:
                insert(r)
    if mask > 1:
        out += group
    return bytes(out)
