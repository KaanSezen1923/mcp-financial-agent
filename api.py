from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import asyncio
from mcp_agent_bot import analyze_stock_with_mcp_and_llm

app = FastAPI(
    title="Borsa Yapay Zeka Tahmin API",
    description="Borsa-MCP üzerinden teknik/pivot verilerini çekerek Ollama (gpt-oss:120b-cloud) ile analiz eden backend sistemi.",
    version="1.0"
)

# Gelen istek verisi şeması
class AnalyzeRequest(BaseModel):
    symbol: str

# Dönecek yanıt verisi şeması
class AnalyzeResponse(BaseModel):
    symbol: str
    prediction: str

@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_stock_endpoint(request: AnalyzeRequest):
    try:
        # Sembolü büyük harflere getir
        symbol = request.symbol.upper().strip()
        
        # Botu çalıştır. llm_response return edilecek.
        result = await analyze_stock_with_mcp_and_llm(symbol)
        
        if result and result.startswith("❌"):
            raise HTTPException(status_code=500, detail=result)
            
        return AnalyzeResponse(symbol=symbol, prediction=result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Borsa AI Tahmin Servisi Çalışıyor!"}

if __name__ == "__main__":
    print("🚀 FastAPI Backend sunucusu başlatılıyor.. (http://localhost:8000/docs üzerinden API uclarını test edebilirsiniz)")
    # Uvicorn ile asenkron sunucuyu başlat (hot reload aktif)
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)
