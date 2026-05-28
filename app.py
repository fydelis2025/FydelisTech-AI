from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for, session
from flask_login import LoginManager, UserMixin, login_user, login_required, current_user, logout_user
import requests
from urllib.parse import urlencode
from transformers import AutoModelForCausalLM, AutoTokenizer
from diffusers import StableDiffusionPipeline, DiffusionPipeline
import torch
import os
import json
from datetime import datetime

# 🤖 DADOS DA SUA CONTA GOOGLE - COLOQUE OS SEUS AQUI!
GOOGLE_CLIENT_ID = "sua id_cliente_aqui_"
GOOGLE_CLIENT_SECRET = "sua senha_secreta_aqui_123456789"
REDIRECT_URI = "http://localhost:5000/login/callback"
SECRET_KEY = "fydelistech_senha_secreta_muito_segura_123456789"

# 🤖 Nome da sua IA
NOME_IA = "FydelisTech-AI"

# Iniciar sistema
app = Flask(__name__)
app.secret_key = SECRET_KEY

# 🔧 CONFIGURAÇÕES
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# 🔐 LOGIN
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# 🧑 Usuário
class Usuario(UserMixin):
    def __init__(self, id, nome, email, foto):
        self.id = id
        self.nome = nome
        self.email = email
        self.foto = foto

@login_manager.user_loader
def carregar_usuario(user_id):
    if 'usuario' in session:
        dados = session['usuario']
        return Usuario(dados['id'], dados['nome'], dados['email'], dados['foto'])
    return None

# 📂 PASTAS
PASTA_USUARIOS = "usuarios"
os.makedirs(PASTA_USUARIOS, exist_ok=True)

# ==========================
# ⚙️ CONFIGURAÇÕES PARA SEU PC (CPU)
# ==========================
device = "cpu"
torch_dtype = torch.float32
torch.set_num_threads(2) # Controla o uso do processador para não travar
print(f"🚀 Usando: {device.upper()} (Otimizado)")

# ==========================
# 🧠 CÉREBRO DE CONVERSA
# ==========================
print(f"🧠 Carregando cérebro de conversa...")
modelo_chat = "microsoft/DialoGPT-small"
tokenizador = AutoTokenizer.from_pretrained(modelo_chat)
modelo_chat = AutoModelForCausalLM.from_pretrained(modelo_chat).to(device)

# ==========================
# 🖼️ CÉREBRO DE IMAGEM (CORRIGIDO E OTIMIZADO)
# ==========================
print("🎨 Carregando gerador de imagens...")
modelo_imagem = "CompVis/stable-diffusion-v1-4"
gerador_imagem = StableDiffusionPipeline.from_pretrained(
    modelo_imagem,
    torch_dtype=torch_dtype,
    safety_checker=None,
    low_cpu_mem_usage=True,
    cache_dir="./modelos_cache"
)
gerador_imagem.enable_attention_slicing()
gerador_imagem = gerador_imagem.to(device)

# ==========================
# 🎬 CÉREBRO DE VÍDEO (NOVO ADICIONADO)
# ==========================
print("🎬 Carregando gerador de vídeos...")
modelo_video = "damo-vilab/text-to-video-ms-1.7b"
gerador_video = DiffusionPipeline.from_pretrained(
    modelo_video,
    torch_dtype=torch_dtype,
    low_cpu_mem_usage=True,
    cache_dir="./modelos_cache"
)
gerador_video.enable_vae_slicing()
gerador_video.enable_attention_slicing()
gerador_video = gerador_video.to(device)

print(f"✅ {NOME_IA} está 100% PRONTA!")

# ==========================
# 💾 FUNÇÕES DE SALVAMENTO
# ==========================
def pegar_caminho_usuario(user_id):
    caminho = os.path.join(PASTA_USUARIOS, str(user_id))
    os.makedirs(caminho, exist_ok=True)
    return caminho

def carregar_historico(user_id):
    caminho_arq = os.path.join(pegar_caminho_usuario(user_id), "historico.json")
    if os.path.exists(caminho_arq):
        with open(caminho_arq, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"conversas": [], "midias": []}

def salvar_dados(user_id, tipo, conteudo, caminho=None):
    dados = carregar_historico(user_id)
    registro = {"data": datetime.now().strftime('%d/%m/%Y %H:%M:%S'), "conteudo": conteudo}
    if caminho: registro["caminho"] = caminho
    if tipo == "conversa": dados["conversas"].append(registro)
    else: dados["midias"].append(registro)
    caminho_arq = os.path.join(pegar_caminho_usuario(user_id), "historico.json")
    with open(caminho_arq, 'w', encoding='utf-8') as f: json.dump(dados, f, ensure_ascii=False, indent=2)

# ==========================
# 🌐 ROTAS DE LOGIN (CORRIGIDO)
# ==========================
@app.route('/login')
def login():
    if current_user.is_authenticated: return redirect(url_for('pagina_principal'))
    return render_template('login.html', nome_ia=NOME_IA)

@app.route('/login/google')
def login_google():
    params = {
        'client_id': GOOGLE_CLIENT_ID,
        'redirect_uri': REDIRECT_URI,
        'response_type': 'code',
        'scope': 'openid email profile',
        'access_type': 'offline',
        'prompt': 'select_account'
    }
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
    return redirect(auth_url)

@app.route('/login/callback')
def login_callback():
    codigo = request.args.get('code')
    if not codigo: return "Erro. <a href='/login'>Tentar novamente</a>"

    dados_token = {
        'code': codigo,
        'client_id': GOOGLE_CLIENT_ID,
        'client_secret': GOOGLE_CLIENT_SECRET,
        'redirect_uri': REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    resposta = requests.post('https://oauth2.googleapis.com/token', data=dados_token)
    dados_resposta = resposta.json()
    token_acesso = dados_resposta.get('access_token')
    if not token_acesso: return "Erro no token. <a href='/login'>Tentar novamente</a>"

    usuario_info = requests.get('https://www.googleapis.com/oauth2/v1/userinfo', headers={'Authorization': f'Bearer {token_acesso}'}).json()
    
    usuario = Usuario(usuario_info['id'], usuario_info['name'], usuario_info['email'], usuario_info['picture'])
    session['usuario'] = {'id': usuario.id, 'nome': usuario.nome, 'email': usuario.email, 'foto': usuario.foto}
    login_user(usuario)
    return redirect(url_for('pagina_principal'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('login'))

# ==========================
# 🌐 ROTAS DA IA
# ==========================
@app.route('/ia')
@login_required
def pagina_principal():
    return render_template('index.html', nome_ia=NOME_IA, usuario=current_user)

# 💬 CONVERSA
@app.route('/conversar', methods=['POST'])
@login_required
def conversar():
    mensagem_usuario = request.json.get('mensagem', '').strip()
    if not mensagem_usuario: return jsonify({"resposta": "⚠️ Digite algo!"})

    if 'historico_conversa' not in session: session['historico_conversa'] = None
    historico_conversa = session['historico_conversa']

    novo_texto = tokenizador.encode(mensagem_usuario + tokenizador.eos_token, return_tensors='pt').to(device)
    entrada = novo_texto if historico_conversa is None else torch.cat([torch.tensor(historico_conversa).to(device), novo_texto], dim=-1)

    saida = modelo_chat.generate(entrada, max_length=1000, pad_token_id=tokenizador.eos_token_id, do_sample=True, top_p=0.9, top_k=40, temperature=0.7)
    session['historico_conversa'] = saida.cpu().numpy().tolist()
    resposta = tokenizador.decode(saida[:, entrada.shape[-1]:][0], skip_special_tokens=True)
    if not resposta: resposta = "🤔 Não entendi..."

    salvar_dados(current_user.id, "conversa", f"Você: {mensagem_usuario} | IA: {resposta}")
    return jsonify({"tipo": "texto", "conteudo": resposta})

# 🖼️ GERAR IMAGEM (CORRIGIDO PARA APARECER NA TELA)
@app.route('/gerar-imagem', methods=['POST'])
@login_required
def gerar_imagem():
    descricao = request.json.get('descricao', '').strip()
    if not descricao: return jsonify({"erro": "⚠️ Descreva o que desenhar!"})

    try:
        # ⚡ Configurações para gerar rápido e sem travar
        imagem = gerador_imagem(
            descricao, 
            num_inference_steps=12, 
            guidance_scale=7.0,
            height=384, 
            width=384
        ).images[0]
        
        nome_arquivo = f"imagem_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        caminho_usuario = pegar_caminho_usuario(current_user.id)
        caminho_completo = os.path.join(caminho_usuario, nome_arquivo)
        caminho_relativo = f"/usuarios/{current_user.id}/{nome_arquivo}"
        
        imagem.save(caminho_completo)
        salvar_dados(current_user.id, "imagem", descricao, caminho_relativo)

        # ✅ Retorna o caminho correto para a tela mostrar
        return jsonify({"tipo": "imagem", "conteudo": "✅ Imagem criada!", "caminho": caminho_relativo})
        
    except Exception as e:
        print(f"ERRO IMAGEM: {e}")
        return jsonify({"erro": f"❌ Erro: {str(e)}"})

# 🎬 GERAR VÍDEO (NOVO ADICIONADO)
@app.route('/gerar-video', methods=['POST'])
@login_required
def gerar_video():
    descricao = request.json.get('descricao', '').strip()
    if not descricao: return jsonify({"erro": "⚠️ Descreva o que quer ver no vídeo!"})

    try:
        # ⚡ Vídeo curto e leve para CPU
        video_frames = gerador_video(
            descricao, 
            num_inference_steps=15, 
            num_frames=8 # Quantidade de quadros (curto para ser leve)
        ).frames
        
        nome_arquivo = f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        caminho_usuario = pegar_caminho_usuario(current_user.id)
        caminho_completo = os.path.join(caminho_usuario, nome_arquivo)
        caminho_relativo = f"/usuarios/{current_user.id}/{nome_arquivo}"
        
        from diffusers.utils import export_to_video
        export_to_video(video_frames, caminho_completo, fps=4) # FPS baixo para arquivo pequeno
        salvar_dados(current_user.id, "video", descricao, caminho_relativo)

        return jsonify({"tipo": "video", "conteudo": "✅ Vídeo criado!", "caminho": caminho_relativo})
        
    except Exception as e:
        print(f"ERRO VÍDEO: {e}")
        return jsonify({"erro": f"❌ Erro: {str(e)}"})

# 📜 HISTÓRICO
@app.route('/carregar-historico')
@login_required
def carregar_historico_rota():
    return jsonify(carregar_historico(current_user.id))

# 📂 SERVIR ARQUIVOS
@app.route('/usuarios/<user_id>/<nome_arquivo>')
@login_required
def servir_arquivo(user_id, nome_arquivo):
    return send_from_directory(pegar_caminho_usuario(user_id), nome_arquivo)

# 🏠 ROTA INICIAL
@app.route('/')
def home():
    if current_user.is_authenticated: return redirect(url_for('pagina_principal'))
    return redirect(url_for('login'))

# 🚀 RODAR
if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, host='0.0.0.0')