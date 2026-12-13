"""
SYN Flood Olaylarının Savunma Odaklı Modellenmesi
-------------------------------------------------
Bu betik GERÇEK AĞ TRAFİĞİ ÜRETMEZ. Hiçbir sokete/IP'ye paket göndermez.
Sunucunun TCP "yarı açık bağlantı kuyruğu" (SYN backlog) davranışını
tamamen sentetik (rastgele üretilmiş) verilerle, ayrık zamanlı olarak simüle eder.

Model:
  - Kuyruk kapasitesi B (backlog). Her yeni SYN kuyrukta bir yer kaplar.
  - Normal istemci: el sıkışmayı RTT süresi içinde tamamlar, kuyruktan çıkar.
  - Yarı açık (sahte) kayıt: el sıkışma tamamlanmaz; zaman aşımı T dolana kadar
    kuyrukta kalır (SYN-ACK yeniden deneme süresi).
  - Kuyruk doluysa yeni SYN düşürülür -> meşru istemci bağlanamaz.
  - SYN cookie açıkken: kuyruk dolu olsa bile meşru istemci durum tutulmadan
    kabul edilir; sahte kayıtlar kuyruğu doldursa da hizmet sürer.

Çıktılar ./cikti klasörüne yazılır (CSV + PNG grafikler).
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CIKTI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cikti")
os.makedirs(CIKTI, exist_ok=True)

DT = 0.01            # zaman adımı (s)
SURE = 60.0          # toplam simülasyon süresi (s)
YOGUN_BAS, YOGUN_BIT = 20.0, 40.0   # yoğun dönem penceresi (s)
NORMAL_HIZ = 50.0    # meşru bağlantı isteği / s
RTT_ARALIK = (0.02, 0.20)           # meşru el sıkışma süresi (s)
TOHUM = 42


def simule_et(backlog, zaman_asimi, sahte_hiz, syn_cookie=False, tohum=TOHUM):
    """Tek bir senaryoyu simüle eder, saniyelik zaman serisi döndürür."""
    rng = np.random.default_rng(tohum)
    adim = int(SURE / DT)
    kuyruk = np.empty(0)          # kuyruktaki kayıtların çıkış zamanları
    saniye = int(SURE)
    doluluk = np.zeros(saniye)
    istek = np.zeros(saniye)
    basari = np.zeros(saniye)
    dusen = np.zeros(saniye)

    for i in range(adim):
        t = i * DT
        s = int(t)
        kuyruk = kuyruk[kuyruk > t]                 # süresi dolanları çıkar

        n_mesru = rng.poisson(NORMAL_HIZ * DT)
        n_sahte = rng.poisson(sahte_hiz * DT) if YOGUN_BAS <= t < YOGUN_BIT else 0

        # sahte (yarı açık) kayıtlar: el sıkışma tamamlanmaz, T kadar kalır
        bos = backlog - len(kuyruk)
        eklenecek = min(n_sahte, max(bos, 0))
        if eklenecek:
            kuyruk = np.concatenate([kuyruk, np.full(eklenecek, t + zaman_asimi)])

        # meşru istemciler (sırası rastgele; sahtelerle aynı adımda yarışır)
        for _ in range(n_mesru):
            istek[s] += 1
            if len(kuyruk) < backlog:
                rtt = rng.uniform(*RTT_ARALIK)
                kuyruk = np.append(kuyruk, t + rtt)
                basari[s] += 1
            elif syn_cookie:
                basari[s] += 1          # durumsuz kabul (cookie)
            else:
                dusen[s] += 1

        doluluk[s] = max(doluluk[s], len(kuyruk))

    oran = np.divide(basari, istek, out=np.ones_like(basari), where=istek > 0)
    return {"doluluk": doluluk, "istek": istek, "basari": basari,
            "dusen": dusen, "oran": oran}


SENARYOLAR = [
    # ad, backlog, zaman aşımı (s), sahte kayıt hızı (/s), syn cookie
    ("S1 Normal trafik",             128, 30.0,    0, False),
    ("S2 Yoğun, savunmasız",         128, 30.0,  300, False),
    ("S3 Yoğun, büyük kuyruk",      1024, 30.0,  300, False),
    ("S4 Yoğun, büyük kuyruk+kısa T",1024,  3.0,  300, False),
    ("S5 Yoğun, SYN cookie",         128, 30.0,  300, True),
]


def main():
    sonuclar = {}
    for ad, b, T, h, c in SENARYOLAR:
        sonuclar[ad] = simule_et(b, T, h, c)

    # --- zaman serisi CSV
    with open(os.path.join(CIKTI, "zaman_serisi.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["senaryo", "saniye", "kuyruk_doluluk", "mesru_istek", "basarili", "dusen", "basari_orani"])
        for ad, r in sonuclar.items():
            for s in range(int(SURE)):
                w.writerow([ad, s, int(r["doluluk"][s]), int(r["istek"][s]), int(r["basari"][s]),
                            int(r["dusen"][s]), round(float(r["oran"][s]), 3)])

    # --- özet CSV (yoğun pencere içi)
    pencere = slice(int(YOGUN_BAS), int(YOGUN_BIT))
    ozet = []
    for (ad, b, T, h, c) in SENARYOLAR:
        r = sonuclar[ad]
        ist = r["istek"][pencere].sum()
        bas = r["basari"][pencere].sum()
        ozet.append([ad, b, T, h, "evet" if c else "hayır",
                     int(r["doluluk"][pencere].max()), int(ist), int(bas),
                     int(r["dusen"][pencere].sum()), round(float(100 * bas / ist), 1),
                     round(h * T)])
    with open(os.path.join(CIKTI, "ozet.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["senaryo", "backlog", "zaman_asimi_s", "sahte_hiz_s", "syn_cookie",
                    "maks_doluluk", "mesru_istek", "basarili", "dusen", "basari_%", "beklenen_doluluk_lambdaT"])
        w.writerows(ozet)
    for satir in ozet:
        print(satir)

    t = np.arange(int(SURE))
    renk = ["#2b7a3d", "#c0392b", "#e67e22", "#2c6fbb", "#8e44ad"]
    cizgi = ["-", "-", "--", "-.", ":"]   # üst üste binen eğriler ayırt edilsin
    kalin = [3.5, 3.5, 2.2, 2.2, 2.2]

    # --- Grafik 1: kuyruk doluluğu
    fig, ax = plt.subplots(figsize=(10, 5))
    for (ad, b, *_), k, ls, lw in zip(SENARYOLAR, renk, cizgi, kalin):
        ax.plot(t, sonuclar[ad]["doluluk"], label=f"{ad} (B={b})", color=k, ls=ls, lw=lw)
    ax.axvspan(YOGUN_BAS, YOGUN_BIT, color="grey", alpha=0.15, label="Yoğun dönem")
    ax.set_yscale("symlog", linthresh=10)
    ax.set_xlabel("Zaman (s)"); ax.set_ylabel("Kuyruktaki yarı açık kayıt (maks)")
    ax.set_title("Bağlantı kuyruğu doluluğu – senaryo karşılaştırması")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(CIKTI, "grafik1_kuyruk_doluluk.png"), dpi=150); plt.close(fig)

    # --- Grafik 2: meşru başarı oranı
    fig, ax = plt.subplots(figsize=(10, 5))
    for (ad, *_), k, ls, lw in zip(SENARYOLAR, renk, cizgi, kalin):
        ax.plot(t, 100 * sonuclar[ad]["oran"], label=ad, color=k, ls=ls, lw=lw)
    ax.axvspan(YOGUN_BAS, YOGUN_BIT, color="grey", alpha=0.15, label="Yoğun dönem")
    ax.set_ylim(-5, 105)
    ax.set_xlabel("Zaman (s)"); ax.set_ylabel("Meşru bağlantı başarı oranı (%)")
    ax.set_title("Kuyruk doluluğunun meşru kullanıcılara etkisi")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(CIKTI, "grafik2_basari_orani.png"), dpi=150); plt.close(fig)

    # --- Grafik 3: duyarlılık analizi (yoğunluk vs başarı, farklı B ve T)
    hizlar = [0, 2, 5, 10, 25, 50, 100, 200, 400]
    konfig = [(128, 30.0), (128, 3.0), (1024, 30.0), (1024, 3.0)]
    fig, ax = plt.subplots(figsize=(10, 5))
    duyarlilik = []
    for b, T in konfig:
        y = []
        for h in hizlar:
            r = simule_et(b, T, h)
            ist = r["istek"][pencere].sum()
            y.append(float(100 * r["basari"][pencere].sum() / ist))
            duyarlilik.append([b, T, h, round(y[-1], 1)])
        ax.plot(hizlar, y, marker="o", lw=2, label=f"B={b}, T={T:g}s  (eşik λ≈{b/T:.0f}/s)")
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlabel("Sentetik yarı açık kayıt hızı λ (kayıt/s)")
    ax.set_ylabel("Yoğun dönemde meşru başarı (%)")
    ax.set_title("Duyarlılık analizi: kuyruk kapasitesi (B) ve zaman aşımı (T)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(CIKTI, "grafik3_duyarlilik.png"), dpi=150); plt.close(fig)
    with open(os.path.join(CIKTI, "duyarlilik.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["backlog", "zaman_asimi_s", "sahte_hiz_s", "basari_%"])
        w.writerows(duyarlilik)
    for d in duyarlilik:
        print(d)


if __name__ == "__main__":
    main()
