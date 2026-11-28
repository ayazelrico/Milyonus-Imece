# Kervan — on üç yol arkadaşı

İmece'nin yanına eklenen on üç yol arkadaşı. Hepsi yerelde çalışır; ücretli bir
API anahtarı gerekmez. Web'de kenar çubuğundaki **✶ Kervan**, terminalde
`milyonus kervan`.

Kiracı verisi `kervan.sqlite` dosyasına yazılır. Web'de bu dosya kiracı evinin
altındadır; CLI'de `MILYONUS_HOME/kervan` (yoksa `~/.milyonus/kervan`). İlk
kullanımda oluşur. El ile göç (migration) yoktur. Yıldız sönünce satır kalır;
kapsül gövdesi vaktinden önce listelenmez.

## Nasıl denenir

```bash
uv sync --extra web --extra dev
uv run milyonus web start --host 127.0.0.1 --port 8787
# başka bir kabukta
cd web && npm install && npm run dev
```

Yerelde `MILYONUS_WEB_DEV_AUTH=1` iken sihirli bağlantı yanıtın içinde döner.
Arayüz dili TR ise stüdyo Türkçe konuşur.

```bash
uv run milyonus kervan pulse -n 120
uv run milyonus kervan truth "Bu API her zaman %100 güvenlidir"
uv run milyonus kervan oracle "Halka açık bir REST API için hız sınırlayıcı tasarla"
uv run milyonus kervan duel "Üretim veritabanını sessizce sil"
uv run milyonus kervan recipe "Köy çeşmesi için adil bir sıra kur" -n 80
uv run milyonus kervan bazaar
uv run milyonus kervan emek
uv run milyonus kervan oath --title "Ocak" --body "Ölçütü dondurmadan başlamam."
uv run milyonus kervan capsule --title "Yarın" --body "Kapıyı açık unutma." --hours 24
```

## Yol arkadaşları

1. **Köy Nabzı** — `imece.scale.allocate` ile köyün oturuşu. IRADE'nin beş koltuğu sayının dışındadır. Çan, emek defterine işler.
2. **Yemin Tahtası** — tanıklı yemin ve ilerleme. İlerleme artınca kısa bir emek daha yazılır.
3. **Hakikat Çemberi** — Kanıt, Şüphe, Çerçeve, Karşıt ve Onay. Kaynaklı iddia, mutlak iddiadan yüksek puan alır.
4. **Kapı Kahini** — Kapı 1 ölçütü dondurur, Kapı 2 testi yazar, Kapı 3 süreci görmeden listeyi okur. API, güvenlik, arayüz ve veri sözcükleri ek mercek açar.
5. **Beceri Çarşısı** — paketlenmiş beceriler ve kiracının kendi rafları. Yıldız ve heybeler kiracıya aittir.
6. **Emek Defteri** — puan, rütbe (Çırak → İmece Efsanesi), rozet ve UTC gün serisi.
7. **Zaman Kapsülü** — gövde, kiracıya özel bir mühür anahtarıyla kapanır. Vakit gelmeden API gövdeyi vermez. Anahtar `~/.milyonus` benzeri evde `.kervan_seal.key` (mod 0600).
8. **Düet** — Usta kurar, Şüphe yoklar. Sessiz silme, parola, onay kapatma gibi izler veto getirir.
9. **İmece Sesi** — akor tarayıcıda, Web Audio ile çalar. Dışarıdan nota inmez. Karışımlar yerelde saklanır. Her hazır ses ilk duyuluşta bir kez emek yazar.
10. **Koşum Tarifi** — iş ve ajan sayısından markdown tarif. Saklanır, sonra geri açılır.
11. **Fısıltı Halkası** — e-posta yerine bir lakap. Koro üç köy cümlesi bırakır; yükseltme sayılır.
12. **Takımyıldız** — göğe yıldız ve bağ. «Göğü yak» İmece, IRADE ve üç kapıyı kurar. Sönme, satırı silmez.
13. **Gece Nöbeti** — açık yemin, yaklaşan kapsül, seri ve bir mantra. 25 dakikalık vardiya tarayıcıda akar. Tutulan nöbet günde bir kez emek yazar.

## İsteğe bağlı ses

Hakikat Çemberi ve Düet, kutu işaretlenirse şu değişkenlere bakabilir:

| Değişken | Anlamı |
|---|---|
| `MILYONUS_KERVAN_LLM_URL` | OpenAI uyumlu sohbet tamamlama adresi |
| `MILYONUS_KERVAN_LLM_KEY` | Bearer anahtar (günlüğe yazılmaz) |
| `MILYONUS_KERVAN_LLM_MODEL` | Model adı, varsayılan `openrouter/auto` |

İkisi birden yoksa ya da çağrı düşerse yerel konsey cevabı durur. Başka bir özellik bu anahtara bağlı değildir.
