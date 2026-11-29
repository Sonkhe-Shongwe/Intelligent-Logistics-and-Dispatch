"""Pure, offline text policy for the P0.10 OCI inspector; no external I/O."""
import hashlib
import unicodedata


class Hold(Exception):
    pass


class TextHold(Hold):
    def __init__(self, field, reason, value, limit):
        super().__init__("TEXT_INVALID")
        self.diagnostic = {"field": field, "reason": reason, "limit_bytes": limit}
        if isinstance(value, str):
            self.diagnostic["characters"] = len(value)
            # Bound diagnostic work and never emit the original text.
            if len(value) <= 4096:
                raw = value.encode("utf-8", errors="surrogatepass")
                self.diagnostic.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def safe_text(s, limit=300, *, field="generic", unicode_path=False):
    def reject(reason):
        raise TextHold(field, reason, s, limit)
    if not isinstance(s, str):
        reject("TYPE")
    if len(s) > limit:
        reject("LENGTH")
    try:
        raw = s.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        reject("INVALID_UTF8")
    if len(raw) > limit:
        reject("BYTE_LENGTH")
    if unicode_path:
        # Preserve exact Linux names, without case-folding or normalisation.
        # Reject controls, format/bidi characters, surrogates, private-use,
        # unassigned codepoints and Unicode line/paragraph separators.
        if any(unicodedata.category(c).startswith("C") or unicodedata.category(c) in ("Zl", "Zp") for c in s):
            reject("UNSAFE_CODEPOINT")
    elif any(not 32 <= ord(c) < 127 for c in s):
        reject("ASCII_REQUIRED")
    return s


def path_name(n, *, field="archive_member"):
    safe_text(n, 1024, field=field, unicode_path=True)
    if n.startswith("/") or "\\" in n:
        raise Hold("MEMBER_PATH")
    parts = n.split("/")
    if ".." in parts:
        raise Hold("MEMBER_TRAVERSAL")
    return "/".join(x for x in parts if x not in ("", "."))


def link_parts(target):
    safe_text(target, 1024, field="symlink_target", unicode_path=True)
    if "\\" in target or target == "":
        raise Hold("LINK_PATH")
    return target.split("/")


def self_test_text():
    count = 0
    def check(ok):
        nonlocal count
        if not ok:
            raise Hold("TEXT_REGRESSION")
        count += 1
    def blocked(fn, code, field=None, reason=None):
        try:
            fn()
        except Hold as e:
            check(str(e) == code and (field is None or isinstance(e, TextHold)
                  and e.diagnostic["field"] == field and e.diagnostic["reason"] == reason
                  and "value" not in e.diagnostic))
        else:
            raise Hold("TEXT_REGRESSION_NOT_BLOCKED")
    check(path_name("./usr/share/日本語/café") == "usr/share/日本語/café")
    check(path_name("café") != path_name("cafe\u0301"))
    check(link_parts("../日本語/café") == ["..", "日本語", "café"])
    check(link_parts("/usr/share/café") == ["", "usr", "share", "café"])
    check(path_name("café", field="hardlink_target") == "café")
    check(path_name("a//./b") == "a/b")
    blocked(lambda: path_name("../x"), "MEMBER_TRAVERSAL")
    blocked(lambda: path_name("/x"), "MEMBER_PATH")
    blocked(lambda: path_name("a\\x"), "MEMBER_PATH")
    blocked(lambda: link_parts(""), "LINK_PATH")
    blocked(lambda: link_parts("a\\x"), "LINK_PATH")
    for c in ("\x00", "\x1b", "\x7f", "\u0085", "\u202e", "\u2028", "\u2029", "\ue000"):
        blocked(lambda c=c: path_name("a"+c), "TEXT_INVALID", "archive_member", "UNSAFE_CODEPOINT")
    blocked(lambda: path_name("bad\udcff"), "TEXT_INVALID", "archive_member", "INVALID_UTF8")
    blocked(lambda: path_name("x"*1025), "TEXT_INVALID", "archive_member", "LENGTH")
    blocked(lambda: path_name("é"*513), "TEXT_INVALID", "archive_member", "BYTE_LENGTH")
    check(path_name("é"*512) == "é"*512)
    blocked(lambda: safe_text("libé.so", field="elf_needed"), "TEXT_INVALID", "elf_needed", "ASCII_REQUIRED")
    blocked(lambda: safe_text("bad\n", field="http_etag"), "TEXT_INVALID", "http_etag", "ASCII_REQUIRED")
    blocked(lambda: safe_text(None, field="elf_machine"), "TEXT_INVALID", "elf_machine", "TYPE")
    blocked(lambda: path_name("x\u202e", field="hardlink_target"), "TEXT_INVALID", "hardlink_target", "UNSAFE_CODEPOINT")
    blocked(lambda: link_parts("x\u202e"), "TEXT_INVALID", "symlink_target", "UNSAFE_CODEPOINT")
    check(safe_text("libsqlite3.so.0", field="elf_needed") == "libsqlite3.so.0")
    try:
        path_name("x\x00")
    except TextHold as e:
        check(e.diagnostic == {"field":"archive_member", "reason":"UNSAFE_CODEPOINT", "limit_bytes":1024,
                               "characters":2, "bytes":2, "sha256":hashlib.sha256(b"x\x00").hexdigest()})
    else:
        raise Hold("TEXT_REGRESSION_NOT_BLOCKED")
    return count


if __name__ == "__main__":
    print("LAP_OCI_TEXT_SELF_TEST_PASS", self_test_text())
