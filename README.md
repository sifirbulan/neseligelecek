# Neşeligelecek — AI Destekli Global Eğitim, Ticaret & Yazılım B2B/B2C Platformu

Yurt içi ve yurt dışı **Eğitim**, **Uluslararası Ticaret (İhracat/İthalat)** ve **Yapay Zeka Destekli Yazılım** hizmetlerini tek bir **B2B/B2C Pazaryeri** ve **SaaS Yönetim Paneli** altında birleştiren, 4 dilli (**TR / EN / DE / AR + RTL**) canlıya hazır web uygulaması.

## Öne Çıkan Modüller
1. **Executive SaaS Dashboard**: SQLite destekli canlı işlem hacmi (GMV), sektör bazlı dağılım, uluslararası erişim oranı ve son talepler/teklifler.
2. **B2B / B2C Global Pazaryeri**: Yurt içi/yurt dışı eğitim programları, B2B ticaret koridorları ve kurumsal yazılım paketleri. Çoklu filtreleme, çoklu para birimi (`USD`, `EUR`, `TRY`), anında **Başvuru / RFQ Talebi** ve **Yeni İlan Yayınlama**.
3. **AI Yazılım Kapsam & Teklif Motoru**: Proje fikri, hedef coğrafya, platformlar ve uyumluluk (KVKK/GDPR/ISO 27001) parametreleriyle otomatik sistem mimarisi, WBS modül kırılımı, Gantt sprint yol haritası, ekip planı ve 3 kademeli bütçe teklifi üretir. **PDF yazdırabilir** ve **tek tıkla aktif yazılım projesine** dönüştürebilir.
4. **Siparişler, Başvurular & RFQ Yönetimi**: Eğitim başvuruları, B2B ticaret RFQ'ları ve yazılım sözleşmelerinin canlı durum takibi (`Beklemede` -> `Tamamlandı`).
5. **AI Çok Dilli Danışman**: Doğal dildeki soruları analiz ederek canlı katalogdan en yüksek uyumlu çözümleri eşleştirir.
6. **4 Dil + Otomatik RTL & Canlı LLM Desteği**: Türkçe, İngilizce, Almanca ve Arapça (RTL). API anahtarı olmadan yerleşik hibrit AI motoruyla çalışır; Ayarlar ekranından isteğe bağlı Gemini/OpenAI anahtarı eklenebilir.

## Hızlı Çalıştırma (Windows)
- `start.bat` dosyasına çift tıklayın veya terminalden çalıştırın:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
- Uygulama: `http://127.0.0.1:8000`
- Swagger / OpenAPI Dokümantasyonu: `http://127.0.0.1:8000/docs`

## Docker ile Canlıya Alma (Production)
```bash
docker build -t neseligelecek .
docker run -p 8000:8000 neseligelecek
```
