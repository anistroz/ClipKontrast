"""Pro's price by where the visitor is (studio/geo.py): India's address ranges read from APNIC's list, an Indian address
priced in rupees, any other in dollars, decided by the website (a VPN counts) and never by the page."""
import json, os, sys, tempfile, time
os.environ.update(CLIPKONTRAST_DATA=tempfile.mkdtemp(prefix="ck-geo-"), DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1", CLIPKONTRAST_FETCH_MODEL="0")
sys.path.insert(0, ".")
from studio import config, geo, server  # noqa: E402
fails = []


def check(n, got, want=True):
    ok = want(got) if callable(want) else got == want
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


SAMPLE = """2|apnic|20261201|99999|19830613|20261130|+1000
apnic|*|ipv4|*|50000|summary
apnic|IN|ipv4|1.6.0.0|1024|20100205|allocated
apnic|IN|ipv4|103.21.124.0|1024|20130510|assigned
apnic|SG|ipv4|103.22.0.0|1024|20130510|allocated
apnic|IN|ipv6|2401:4900::|32|20110503|allocated
apnic|JP|ipv6|2400:2000::|20|20090101|allocated
apnic|IN|ipv4|10.200.0.0|256|20200101|reserved
"""
d = geo.parse(SAMPLE)
check("India's ranges are read from APNIC's list (allocated and assigned; others' and reserved ones left out)", (len(d["v4"]), len(d["v6"])), (2, 1))
(config.DATA_DIR / "geo-in.json").write_text(json.dumps(d), encoding="utf-8")
geo._ranges["at"] = 0.0
geo._ranges["loading"] = True                       # no download in this test
check("an Indian address (IPv4) is in India", geo.region("1.6.3.200"), "in")
check("the last address of a range too", geo.region("1.6.3.255"), "in")
check("the next one isn't", geo.region("1.6.4.0"), "global")
check("a Singapore address is global", geo.region("103.22.1.1"), "global")
check("an Indian IPv6 address is in India", geo.region("2401:4900:1c00::5"), "in")
check("a Japanese IPv6 address is global", geo.region("2400:2000::1"), "global")
check("a US address is global", geo.region("8.8.8.8"), "global")
check("a private or local address can't be told", (geo.region("192.168.1.4"), geo.region("127.0.0.1"), geo.region("nonsense")), ("", "", ""))
check("India pays in rupees, decided from the address, whatever the page asks", server._pro_currency("u", "USD", "1.6.0.9"), "INR")
check("...and elsewhere in dollars, even if the page asks for rupees", server._pro_currency("u", "INR", "8.8.8.8"), "USD")
check("...only an address that can't be told falls back to the page's time-zone guess", server._pro_currency("u", "USD", "127.0.0.1"), "USD")
geo._ranges.update(v4=([], []), v6=([], []), at=time.time())
check("without the list yet, the answer is unknown (the page guesses from the time zone)", geo.region("1.6.3.200"), "")
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
