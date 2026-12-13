# SYN Flood Olaylarının Savunma Odaklı Modellemesi

**Kastamonu Üniversitesi – Ağ ve Bilgi Güvenliği Dersi Proje Ödevi**

- **Hazırlayan:** Rabia Çalışkan (234410082)
- **Ders Sorumlusu:** Ahmet Nusret Özalp

## Amaç
Bağlantı (SYN) kuyruğu doluluğunun meşru kullanıcılar üzerindeki etkisini anlamak. Bu çalışmada gerçek saldırı trafiği üretilmemiştir. Kuyruk davranışı sentetik verilerle simüle edilmiş, normal ve yoğun durumlar karşılaştırılmıştır.

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `SYN_Flood_Modelleme_Raporu.docx` | Proje raporu |
| `syn_kuyruk_simulasyonu.py` | Ayrık zamanlı kuyruk simülasyonu (ağa paket göndermez) |
| `cikti/ozet.csv` | Senaryo karşılaştırma özeti |
| `cikti/zaman_serisi.csv` | Saniyelik ham veriler |
| `cikti/duyarlilik.csv` | Backlog / zaman aşımı duyarlılık analizi |
| `cikti/grafik1-3*.png` | Rapordaki grafikler |

## Çalıştırma
```
pip install numpy matplotlib
python syn_kuyruk_simulasyonu.py
```

## Özet Sonuçlar (yoğun dönem, 20–40 s)
| Senaryo | Meşru bağlantı başarısı |
|---|---|
| S1 Normal trafik | %100 |
| S2 Yoğun, savunmasız (B=128, T=30 s) | %1,8 |
| S3 Yoğun, büyük kuyruk (B=1024) | %16,5 |
| S4 Büyük kuyruk + kısa zaman aşımı (T=3 s) | %100 |
| S5 SYN cookie açık | %100 |

Kuyruğun dolup dolmayacağını yarı açık kayıt geliş hızı ile kuyrukta kalma süresinin çarpımı (λ×T) belirler. SYN cookie ve kısa zaman aşımı en etkili savunmalardır.

![Başarı oranı](cikti/grafik2_basari_orani.png)
