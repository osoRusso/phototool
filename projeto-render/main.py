from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import google.generativeai as genai
import os
import traceback

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. A Rota da IA (Tem que vir antes do site estático)
@app.post("/api/ler-dorsal")
async def ler_dorsal(req: Request):
    try:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return {"numero": "Erro", "status": "err", "error": "Chave da API não configurada no Render."}
        
        genai.configure(api_key=api_key)
        modelo = genai.GenerativeModel('gemini-2.5-flash')
        
        dados = await req.json()
        base64_image = dados.get("image")
        mime_type = dados.get("mimeType", "image/jpeg")

        if not base64_image:
             return {"numero": "Erro", "status": "err", "error": "O servidor não recebeu a imagem."}

        PROMPT_TEXT = """
        Você é um especialista em ler números de dorsais em fotos de mountain bike.
        A imagem mostra um recorte focado no dorsal.
        Concentre-se nos NÚMEROS GRANDES no centro. Ignore textos menores, nomes e sujeira/barro/cabos.
        Retorne APENAS os dígitos do número (ex: 142). Nada mais. Nenhuma explicação.
        Se estiver completamente ilegível, retorne NONE.
        """
        
        conteudo_gemini = [
            PROMPT_TEXT,
            {"mime_type": mime_type, "data": base64_image}
        ]
        
        resposta = modelo.generate_content(conteudo_gemini)
        texto = resposta.text.strip().replace('\n', '')
        numero = ''.join(filter(str.isdigit, texto))
        
        if numero:
            return {"numero": numero, "status": "ok"}
        else:
            return {"numero": "Sem número", "status": "none"}
            
    except Exception as e:
        erro_detalhado = traceback.format_exc()
        print("Erro Interno:", erro_detalhado) 
        return {"numero": "Erro", "status": "err", "error": str(e)}

# 2. Servir o Site (Landing Page e App)
# Isso diz ao Python: "Pegue tudo que está na pasta 'public' e mostre na tela"
app.mount("/", StaticFiles(directory="public", html=True), name="public")