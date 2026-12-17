"""
Privacy mode, second version (10/12): what the profiler sends instead of personal values — kept format prefixes,
counts, formats and the type of personal data detected on the premises — and the privacy rule of the doc_merger
prompt, added ONLY in privacy mode (the prompt of ordinary runs must stay byte-identical). No DB, no LLM.

Run:  PYTHONPATH=. python3proj tests/test_privacy_profile.py
"""
import importlib.util
import os
import sys

from agents.db_profiler import (HIDDEN, _identifier_like_int, common_prefix, detect_type, format_markers, formats,
                                privacy_mask, shape)

passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


cust = [f"CUST{i:06d}" for i in range(1, 201)]
branches = ["Κατάστημα Αθήνα 1", "Κατάστημα Ηράκλειο 2", "Κατάστημα Βόλος 14"]
emails = ["agathi.ch@example.com", "zfount@example.org", "platon94@mail.gr"]
tax = [f"{100000000 + 7919 * i}" for i in range(93)] + [f"EL{200000000 + 7919 * i}" for i in range(7)]
nat = [f"{300000000 + 7919 * i}" for i in range(100)]
phones = ["2040352731", "(+30) 2819 474473", "2922061611", "6985855519", "2770 269 553", "+30 2177 395517"]
plain10 = [f"{4000000000 + 7919 * i}" for i in range(100)]

# kept format prefixes
check("common prefix of record codes = 'CUST' (trailing digits cut)", common_prefix(cust) == "CUST", common_prefix(cust))
check("common prefix of branch names = business word", common_prefix(branches) == "Κατάστημα ")
check("no common prefix in e-mails", common_prefix(emails) == "")
check("no prefix from one value / prefix equal to a value", common_prefix(["CUST1"]) == "" and common_prefix(["AB", "ABC"]) == "")
check("one-letter prefix rejected", common_prefix(["Μαρία", "Μιχάλης"]) == "")
check("country code before digits in 7% of the values is a format marker", format_markers(tax) == {"EL"}, format_markers(tax))
check("names give no markers", format_markers(["Γιώργος Π.", "Μαρία Κ.", "ΚΩΣΤΑΣ ΠΑΠΑΣ"]) == set())
check("shape keeps a listed prefix", shape("CUST000123", keep={"CUST"}) == "CUST999999" and shape("EL123", keep={"EL"}) == "EL999")

# type detected on the premises
check("e-mail detected", detect_type(emails) == "e-mail address")
check("phones with mixed formats detected", detect_type(phones) == "phone number", detect_type(phones))
check("tax / VAT number from the EU VAT prefix", detect_type(tax).startswith("tax / VAT number"), detect_type(tax))
check("9-digit numbers without any clue: no type (not a phone)", detect_type(nat) == "", detect_type(nat))
check("plain 10-digit numbers without phone formatting: no type", detect_type(plain10) == "", detect_type(plain10))
check("IBAN with valid checksum", detect_type(["GR1601101250000000012300695", "DE89370400440532013000"])
      == "IBAN-format bank account number (valid IBAN checksums)")
check("IBAN-format without valid checksum still an account number",
      detect_type(["GR894044264842936751", "GR482878447161081219"]) == "IBAN-format bank account number")
check("payment cards by Luhn", detect_type(["4539578763621486", "4716108999716531", "5500005555555559"])
      == "payment card number (Luhn checksum)")
check("Greek tax number by check digit", detect_type(["090000045", "094014201"]) == "Greek tax number (ΑΦΜ check digit)",
      detect_type(["090000045", "094014201"]))
check("Greek postal codes", detect_type(["819 60", "ΤΚ 379 40", "51161", "ΤΚ 28327"]) == "postal code")
check("names: no type", detect_type(["Γιώργος Παπαδόπουλος", "Μαρία Κ."]) == "")
check("formats only when the column has a format", formats(cust, {"CUST"}) == "CUST999999 100%"
      and formats(emails) == "", formats(emails))

# what reaches the model
out = privacy_mask(cust[:3], 10000, cust, 10000, 10000, "CUST")
check("record codes: prefix kept, unique per row, prefix stated",
      out[:3] == ["CUST999999"] * 3 and "unique per row" in out[-1] and "starts with 'CUST'" in out[-1], out)
out = privacy_mask(tax[:3], 10000, tax, 10000, 10000)
check("tax ids: type and EL format stated", "tax / VAT number" in out[-1] and "EL999999999" in out[-1], out)
out = privacy_mask(phones[:3], 10000, phones, 10000, 10000)
check("phones: type stated", "type detected on the premises: phone number" in out[-1], out)
check("no real value reaches the model", not any(v in " ".join(out) for v in phones) and
      not any(v in " ".join(privacy_mask(tax[:3], 10000, tax, 10000, 10000)) for v in tax))
out = privacy_mask(["Παπατρέχας-Νικολάου"], 783, ["Παπατρέχας-Νικολάου"], 784, 10000)
check("sparse column: filled rows stated, not 'unique per row'", "in 784 of 10000 rows" in out[-1]
      and "unique per row" not in out[-1], out)
check("low-cardinality codes still pass unchanged", privacy_mask(["ATM", "BR"], 6, ["ATM", "BR", "WEB"], 600, 600)
      == ["ATM", "BR"])
check("a PII value among few distinct values still hides the column",
      privacy_mask(["A"], 3, ["A", "B", "x@y.gr"], 3, 3)[-1].startswith(HIDDEN))
check("note says the stored values are real", "stored values are real" in HIDDEN)

# integer columns
check("integer 9-digit ids look like identifiers", _identifier_like_int([str(100000000 + i) for i in range(50)]))
check("YYYYMMDD integer dates are not hidden", not _identifier_like_int([str(20240101 + i) for i in range(28)]))
check("amounts of varying length are not hidden", not _identifier_like_int([str(v) for v in (5, 120, 9800, 1250000, 77)]))

# prompt: privacy rule only in privacy mode, ordinary prompt unchanged
from agents.doc_merger import _build_prompt

spec = importlib.util.spec_from_file_location("old_merger", "archive/doc_merger_pre_privacy2_20261210.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
text = lambda p: "\n".join(m.prompt.template for m in p.messages)
os.environ.pop("P1_PRIVACY", None)
check("ordinary prompt byte-identical to the one before (both variants)",
      all(text(_build_prompt(v)) == text(old._build_prompt(v)) for v in (False, True)))
os.environ["P1_PRIVACY"] = "mask"
p = text(_build_prompt(False))
check("privacy prompt has the rule and no template braces in it", "PRIVACY MODE" in p and "never name or describe a column as masked" in p
      and set(_build_prompt(False).input_variables) == set(old._build_prompt(False).input_variables))
os.environ.pop("P1_PRIVACY")
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
