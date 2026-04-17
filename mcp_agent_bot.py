import asyncio
import json
import traceback
import httpx
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

# --- OLLAMA YZ ENTEGRASYONU ---
async def ask_ollama(model_name: str, prompt: str) -> str:
    print(f"\n🧠 Ollama LLM ({model_name}) verileri inceliyor ve yorumluyor...")
    try:
        # Ollama'nın varsayılan yerel server adresi
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": model_name,
                    "prompt": prompt,
                    "stream": False # Tam yanıtı bekle
                }
            )
            response.raise_for_status()
            return response.json().get("response", "LLM yanıt oluşturamadı.")
    except Exception as e:
        return (f"\n[Ollama Bağlantı Hatası: {e}]\n"
                f"Lütfen Ollama'nın aktif çalıştığından ve '{model_name}' modelinin indirilmiş (pull) olduğundan emin olun.")

async def analyze_stock_with_mcp_and_llm(symbol):
    print(f"\n🚀 {symbol} için Borsa-MCP Sunucusuna Bağlanılıyor (Github: saidsurucu/borsa-mcp)...\n")
    
    # TCP/SSE sorunlarını aşmak için doğrudan Github üzerinden STDIO (lokal) bağlantısı:
    server_params = StdioServerParameters(
        command="uvx",
        args=["--from", "git+https://github.com/saidsurucu/borsa-mcp.git", "borsa-mcp"],
        env=None
    )
    
    try:
        # STDIO alt süreci (subprocess) olarak MCP sunucusunu ayağa kaldırıyoruz
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                print("✅ MCP Sunucusuna başarılı bir şekilde bağlanıldı (STDIO Protocol).")
                print("📡 Veriler (Pivot ve Teknik Analiz) MCP'den çekiliyor...\n")
                
                # 1. Borsa-MCP üzerinden Pivot Noktalarını Çek
                pivot_result = await session.call_tool(
                    "get_pivot_points", 
                    arguments={"symbol": symbol, "market": "bist"}
                )
                pivot_data = json.loads(pivot_result.content[0].text)
                
                # 2. Borsa-MCP üzerinden Teknik Analizi Çek
                tech_result = await session.call_tool(
                    "get_technical_analysis", 
                    arguments={"symbol": symbol, "market": "bist", "timeframe": "1d"}
                )
                tech_data = json.loads(tech_result.content[0].text)

                # ----- VERİLERİ PARÇALA -----
                current_price = pivot_data.get("current_price")
                levels = pivot_data.get("levels", {})
                pp = levels.get("pivot", 0)
                r1 = levels.get("r1", 0)
                r2 = levels.get("r2", 0)
                r3 = levels.get("r3", 0)
                s1 = levels.get("s1", 0)
                position = pivot_data.get("position", "Belirsiz")
                
                indicators = tech_data.get("indicators", {})
                rsi = indicators.get("rsi_14", 0)
                macd = indicators.get("macd", 0)
                macd_signal = indicators.get("macd_signal", 0)
                
                print("-" * 50)
                print(f"📉 {symbol} - SUNUCUDAN GELEN VERİLER")
                print("-" * 50)
                print(f"Fiyat   : {current_price} TL")
                print(f"Pivot   : {pp:.2f} TL")
                print(f"RSI(14) : {rsi:.2f}")
                print(f"MACD    : {macd:.2f} (Sinyal: {macd_signal:.2f})")
                print(f"Konum   : {position}")

                print("\n" + "=" * 65)
                print("🤖 OLLAMA LLM YARIN İÇİN AÇILIŞ SENARYOSU VE YOL HARİTASI ")
                print("=" * 65)
                
                # Ollama'ya gönderilecek Borsa Promptu:
                prompt_text = f"""
Sen usta ve deneyimli bir Algoritmik Borsa Analistisin. '{symbol}' hissesi için gün sonu teknik analiz ve pivot değerleri bana mcp algoritmik sisteminden aşağıdaki gibi gelmiştir:

- Mevcut Kapanış Fiyatı: {current_price} TL
- Matematiksel Denge Noktası (Pivot): {pp:.2f} TL
- Olası Direnç Hedefleri: R1={r1:.2f} TL, R2={r2:.2f} TL, R3={r3:.2f} TL
- Olası Kar Satışında Destek Tesisleri: S1={s1:.2f} TL
- MCP Algoritması Pozisyon Yorumu: {position}
- Günlük RSI(14): {rsi:.2f} (70 üstü net aşırı alım (şişkinlik), 30 altı net aşırı satım ifade eder)
- Hareket İvmesi (MACD): {macd:.2f}, (Sinyal Hattı: {macd_signal:.2f})

Bu göstergelere göre hissenin 'yarın (bir sonraki iş günü) borsa açılışında' ve seans devamında nasıl bir eğilim ve karakter (Boğa iştahı, Satış Düzeltmesi, Konsolidasyon Yatay vb.) sergileyeceğini adım adım tahmin et.

Lütfen yanıtını madde imleri ile ve Türkçe ver. Kuru sayıları saymak yerine sayılardan piyasa psikolojisini oku ve yarın stratejik olarak ilk hedef ne olmalı onu açıkça belirt.
"""
                
                # Modeli senin isteğine göre doğrudan parametrik verdik.
                llm_response = await ask_ollama(model_name="gpt-oss:120b-cloud", prompt=prompt_text)
                
                return llm_response
                
    except Exception as e:
        traceback.print_exc()
        error_msg = f"❌ İşlem sırasında bir hata oluştu: {e}"
        print(error_msg)
        return error_msg

def main():
    print("=" * 70)
    print("🤖 BORSA-MCP + OLLAMA LLM (%100 GERÇEK YAPAY ZEKA) TAHMİN BOTU 🤖")
    print("=" * 70)
    sembol = input("Değerleme / Tahmin yapılacak BIST kodunu giriniz (örn: GARAN): ").upper()
    
    # Asenkron donguyu başlat
    asyncio.run(analyze_stock_with_mcp_and_llm(sembol))

if __name__ == "__main__":
    main()
