"""Daily petrol price refresh for defaults.json.
Reads several public price pages, accepts a price only when at least two agree."""
import json, re, sys, urllib.request, datetime, collections

SOURCES = [
    ("https://sixty.pk/fuel-prices", r"Petrol\s+Rs\s*([0-9]+(?:\.[0-9]+)?)"),
    ("https://www.urdupoint.com/business/petroleum-prices-in-pakistan.html", r"Petrol\s+is\s+Rs\.?\s*([0-9]+(?:\.[0-9]+)?)"),
    ("https://petrolratetoday.pk/petrol-price-history", r"Petrol\s+costs\s+Rs\s*([0-9]+(?:\.[0-9]+)?)"),
    ("https://www.investify.pk/petrol-price-in-pakistan", r"petrol price in Pakistan today is\s+Rs\s*([0-9]+(?:\.[0-9]+)?)"),
    ("https://shareide.com/petrol-price-pakistan", r"Petrol \(Super\) is Rs\.?\s*([0-9]+(?:\.[0-9]+)?)"),
]
UA = {"User-Agent": "Mozilla/5.0 (compatible; fuel-compare-updater)"}
UR_MONTH = ["جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر"]
EN_MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        html = r.read().decode("utf-8", "replace")
    return re.sub(r"<[^>]+>", " ", html)


prices = []
for url, rx in SOURCES:
    try:
        m = re.search(rx, fetch(url), re.I)
        if m:
            p = float(m.group(1))
            if 100 <= p <= 1000:
                prices.append(p)
                print("ok", url, p)
    except Exception as e:
        print("skip", url, e)

if not prices:
    print("no source readable; leaving file unchanged")
    sys.exit(0)
price, votes = collections.Counter(prices).most_common(1)[0]
if votes < 2:
    print("sources disagree or only one source; leaving file unchanged", prices)
    sys.exit(0)

today = (datetime.datetime.utcnow() + datetime.timedelta(hours=5)).date()
d, mi, y = today.day, today.month - 1, today.year
new = {
    "asof": "%d %s %d" % (d, EN_MONTH[mi], y),
    "petrol": int(price) if price == int(price) else price,
    "petrol_source": "OGRA daily price, %d %s %d" % (d, EN_MONTH[mi], y),
    "petrol_source_ur": "اوگرا کی روزانہ قیمت، %d %s %d" % (d, UR_MONTH[mi], y),
}
try:
    old = json.load(open("defaults.json", encoding="utf-8"))
except Exception:
    old = {}
if old == new:
    print("unchanged")
    sys.exit(0)
json.dump(new, open("defaults.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("updated", new)
