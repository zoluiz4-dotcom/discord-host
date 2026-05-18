# ============================================================
#  BOT DE HOSPEDAGEM DISCORD
#  VISUAL MELHORADO / SISTEMA MAIS PROFISSIONAL
# ============================================================

import discord
from discord.ext import commands
import os
import json
import asyncio
import zipfile
import io
import re
import subprocess
import shutil
import psutil
import signal
from datetime import datetime
from pathlib import Path

# ============================================================
#  CONFIG
# ============================================================

TOKEN = 'SEU_TOKEN_AQUI'
OWNER_ID = 1363187814262509758

DATA_FILE = 'hospedagens.json'
CONFIGS_FILE = 'configs.json'
PROJETOS_DIR = 'projetos'

# ============================================================
#  PLANOS
# ============================================================

PLANOS = {
    'free': {
        'cargo_id': None,
        'limite_mb': 100,
        'max_projetos': 3,
        'max_cpu': 20,
        'max_ram_mb': 256,
        'descricao': '100 MB | 3 projetos | 256 MB RAM | 20% CPU'
    },

    'premium': {
        'cargo_id': None,
        'limite_mb': 1024,
        'max_projetos': 10,
        'max_cpu': 50,
        'max_ram_mb': 512,
        'descricao': '1 GB | 10 projetos | 512 MB RAM | 50% CPU'
    },

    'vip': {
        'cargo_id': None,
        'limite_mb': 5120,
        'max_projetos': 50,
        'max_cpu': 100,
        'max_ram_mb': 1024,
        'descricao': '5 GB | 50 projetos | 1 GB RAM | 100% CPU'
    }
}

# ============================================================
#  CORES
# ============================================================

COR_INFO = discord.Color.from_rgb(88, 101, 242)
COR_SUCESSO = discord.Color.from_rgb(87, 242, 135)
COR_ERRO = discord.Color.from_rgb(237, 66, 69)
COR_ALERTA = discord.Color.from_rgb(254, 231, 92)
COR_ESCURO = discord.Color.from_rgb(35, 39, 42)

# ============================================================
#  BOT
# ============================================================

intents = discord.Intents.all()

bot = commands.Bot(
    command_prefix='?',
    intents=intents,
    help_command=None
)

# ============================================================
#  UTILITARIOS
# ============================================================

def carregar_dados():
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}

def salvar_dados(dados):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)

def carregar_configs():
    try:
        with open(CONFIGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {
            'canal_up_id': None,
            'planos_cargos': {}
        }

def salvar_configs(cfg):
    with open(CONFIGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=4, ensure_ascii=False)

def is_owner(uid):
    return int(uid) == OWNER_ID

def dados_usuario(dados, uid):
    uid = str(uid)

    if uid not in dados:
        dados[uid] = {
            'usado_mb': 0.0,
            'projetos': [],
            'processos': {}
        }

    return dados[uid]

def mb_para_texto(mb):
    if mb >= 1024:
        return f'{mb / 1024:.2f} GB'

    return f'{mb:.2f} MB'

def criar_barra(progresso, total=20):
    cheio = '█'
    vazio = '░'

    preenchido = int((progresso / 100) * total)
    faltando = total - preenchido

    return f'{cheio * preenchido}{vazio * faltando} {progresso}%'

def embed_padrao(titulo, descricao='', cor=COR_INFO):
    embed = discord.Embed(
        title=titulo,
        description=descricao,
        color=cor,
        timestamp=datetime.now()
    )

    embed.set_footer(
        text='Sistema de Hospedagem'
    )

    return embed

async def erro(canal, texto):
    await canal.send(
        embed=embed_padrao(
            'Erro',
            texto,
            COR_ERRO
        )
    )

def get_plano(membro: discord.Member):

    if is_owner(membro.id):
        return 'owner', {
            'limite_mb': 999999,
            'max_projetos': 999999,
            'max_cpu': 100,
            'max_ram_mb': 999999,
            'descricao': 'Ilimitado'
        }

    cfg = carregar_configs()

    for nome, info in PLANOS.items():

        cid = cfg.get('planos_cargos', {}).get(nome)

        if cid:

            cargo = discord.utils.get(
                membro.roles,
                id=int(cid)
            )

            if cargo:
                return nome, info

    return 'free', PLANOS['free']

# ============================================================
#  PROCESS MANAGER
# ============================================================

class ProcessManager:

    def __init__(self):
        self.processos = {}

    def iniciar_bot(
        self,
        usuario_id,
        projeto_nome,
        caminho,
        arquivo_principal
    ):

        caminho_abs = os.path.abspath(caminho)

        arquivo_abs = self._encontrar_arquivo(
            caminho_abs,
            arquivo_principal
        )

        if not arquivo_abs:
            return None, 'Arquivo principal nao encontrado.'

        dir_exec = os.path.dirname(arquivo_abs)

        try:

            venv_path = os.path.join(
                caminho_abs,
                'venv'
            )

            if not os.path.exists(venv_path):

                subprocess.run(
                    ['python', '-m', 'venv', venv_path],
                    capture_output=True,
                    timeout=60
                )

            if os.name == 'nt':

                pip_exe = os.path.join(
                    venv_path,
                    'Scripts',
                    'pip.exe'
                )

                python_exe = os.path.join(
                    venv_path,
                    'Scripts',
                    'python.exe'
                )

            else:

                pip_exe = os.path.join(
                    venv_path,
                    'bin',
                    'pip'
                )

                python_exe = os.path.join(
                    venv_path,
                    'bin',
                    'python'
                )

            req = os.path.join(
                dir_exec,
                'requirements.txt'
            )

            if os.path.exists(req):

                subprocess.run(
                    [
                        pip_exe,
                        'install',
                        '-r',
                        req,
                        '--quiet'
                    ],
                    capture_output=True,
                    timeout=180
                )

            subprocess.run(
                [
                    pip_exe,
                    'install',
                    'discord.py',
                    '--quiet'
                ],
                capture_output=True,
                timeout=60
            )

            log_path = os.path.join(
                caminho_abs,
                'bot.log'
            )

            log_file = open(
                log_path,
                'a',
                encoding='utf-8'
            )

            log_file.write(
                f'\n--- Iniciado em {datetime.now()} ---\n'
            )

            log_file.flush()

            proc = subprocess.Popen(
                [python_exe, arquivo_abs],
                stdout=log_file,
                stderr=log_file,
                cwd=dir_exec,
                preexec_fn=os.setsid if hasattr(os, 'setsid') else None
            )

            self.processos[proc.pid] = {
                'pid': proc.pid,
                'usuario_id': usuario_id,
                'projeto': projeto_nome,
                'processo': proc,
                'log_path': log_path,
                'log_file': log_file,
                'started_at': datetime.now().timestamp()
            }

            return proc.pid, 'Bot iniciado.'

        except Exception as e:
            return None, str(e)

    def _encontrar_arquivo(self, caminho, nome):

        direto = os.path.join(caminho, nome)

        if os.path.exists(direto):
            return direto

        nome_base = os.path.basename(nome)

        for raiz, dirs, arquivos in os.walk(caminho):

            if nome_base in arquivos:
                return os.path.join(raiz, nome_base)

        return None

    def parar_bot(self, pid):

        if pid not in self.processos:
            return False, 'Processo nao encontrado.'

        try:

            info = self.processos[pid]
            proc = info['processo']

            if hasattr(os, 'killpg'):

                try:
                    os.killpg(
                        os.getpgid(proc.pid),
                        signal.SIGTERM
                    )

                except:
                    pass

            else:
                proc.terminate()

            try:
                proc.wait(timeout=5)
            except:
                proc.kill()

            try:
                info['log_file'].close()
            except:
                pass

            del self.processos[pid]

            return True, 'Bot parado.'

        except Exception as e:
            return False, str(e)

    def status_bot(self, pid):

        if pid not in self.processos:
            return False, 'Offline'

        proc = self.processos[pid]['processo']

        if proc.poll() is None:
            return True, 'Online'

        return False, 'Offline'

    def obter_logs(self, pid):

        if pid not in self.processos:
            return None, 'Sem logs.'

        try:

            log_path = self.processos[pid]['log_path']

            with open(
                log_path,
                'r',
                encoding='utf-8',
                errors='replace'
            ) as f:

                texto = f.read()

            return texto[-3500:], None

        except Exception as e:
            return None, str(e)

    def uso_recursos(self, pid):

        if pid not in self.processos:
            return None

        try:

            p = psutil.Process(pid)

            cpu = p.cpu_percent(interval=0.5)

            ram = p.memory_info().rss / (1024 * 1024)

            return {
                'cpu': round(cpu, 1),
                'ram': round(ram, 1)
            }

        except:
            return None

process_manager = ProcessManager()

# ============================================================
#  ANALISADOR ZIP
# ============================================================

ARQUIVOS_PRINCIPAIS = {
    'bot.py',
    'main.py',
    'app.py',
    'run.py',
    'index.py'
}

def analisar_zip(zip_bytes):

    resultado = {
        'valido': False,
        'arquivo_principal': None,
        'dependencias': [],
        'avisos': [],
        'erros': [],
        'tamanho_mb': 0.0,
        'total_arquivos': 0
    }

    try:

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:

            nomes = zf.namelist()

            resultado['total_arquivos'] = len(nomes)

            resultado['tamanho_mb'] = (
                sum(
                    zf.getinfo(n).file_size
                    for n in nomes
                ) / (1024 * 1024)
            )

            for nome in nomes:

                base = os.path.basename(nome)

                if base in ARQUIVOS_PRINCIPAIS:

                    resultado['arquivo_principal'] = nome
                    resultado['valido'] = True

                    break

            if not resultado['valido']:

                resultado['erros'].append(
                    'Arquivo principal nao encontrado.'
                )

                return resultado

            for nome in nomes:

                if os.path.basename(nome) == 'requirements.txt':

                    texto = zf.read(nome).decode(
                        'utf-8',
                        errors='ignore'
                    )

                    for linha in texto.splitlines():

                        linha = linha.strip()

                        if linha and not linha.startswith('#'):

                            pkg = re.split(
                                r'[=<>~!]',
                                linha
                            )[0].strip()

                            resultado['dependencias'].append(pkg)

    except Exception as e:

        resultado['erros'].append(str(e))

    return resultado

# ============================================================
#  READY
# ============================================================

@bot.event
async def on_ready():

    os.makedirs(PROJETOS_DIR, exist_ok=True)

    print()
    print('======================================')
    print(f'BOT ONLINE: {bot.user}')
    print('======================================')
    print()

# ============================================================
#  UP
# ============================================================

@bot.command(name='up')
async def cmd_up(ctx):

    nome_canal = f'hospedagem-{ctx.author.id}'

    canal = discord.utils.get(
        ctx.guild.text_channels,
        name=nome_canal
    )

    if canal:

        await ctx.send(
            embed=embed_padrao(
                'Canal ja existe',
                f'Seu canal: {canal.mention}',
                COR_ALERTA
            )
        )

        return

    overwrites = {

        ctx.guild.default_role:
            discord.PermissionOverwrite(
                read_messages=False
            ),

        ctx.author:
            discord.PermissionOverwrite(
                read_messages=True,
                send_messages=True,
                attach_files=True
            ),

        ctx.guild.me:
            discord.PermissionOverwrite(
                read_messages=True,
                send_messages=True,
                manage_channels=True
            )
    }

    canal = await ctx.guild.create_text_channel(
        nome_canal,
        overwrites=overwrites
    )

    embed = embed_padrao(
        'Ambiente criado',
        (
            'Seu ambiente privado foi criado.\n\n'
            'Envie um arquivo ZIP do seu bot.\n'
            'O ZIP precisa ter:\n\n'
            'bot.py\n'
            'main.py\n'
            'app.py\n'
            'run.py\n'
            'index.py'
        ),
        COR_SUCESSO
    )

    await canal.send(embed=embed)

    await ctx.send(
        embed=embed_padrao(
            'Canal criado',
            f'Seu canal: {canal.mention}',
            COR_SUCESSO
        )
    )

# ============================================================
#  ON MESSAGE
# ============================================================

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    await bot.process_commands(message)

    if not isinstance(message.channel, discord.TextChannel):
        return

    if not message.channel.name.startswith('hospedagem-'):
        return

    if not message.attachments:
        return

    attach = message.attachments[0]

    if not attach.filename.endswith('.zip'):

        await erro(
            message.channel,
            'Envie apenas arquivos ZIP.'
        )

        return

    dados = carregar_dados()

    usuario = dados_usuario(
        dados,
        message.author.id
    )

    await message.channel.send(
        embed=embed_padrao(
            'Novo deploy',
            'Digite o nome do projeto.',
            COR_INFO
        )
    )

    def check(m):
        return (
            m.author == message.author
            and m.channel == message.channel
        )

    try:

        resposta = await bot.wait_for(
            'message',
            timeout=60,
            check=check
        )

    except asyncio.TimeoutError:

        await erro(
            message.channel,
            'Tempo esgotado.'
        )

        return

    nome_projeto = resposta.content.strip()

    msg = await message.channel.send(
        embed=embed_padrao(
            'Analisando arquivo',
            (
                f'{criar_barra(10)}\n'
                'Preparando sistema...'
            ),
            COR_INFO
        )
    )

    await asyncio.sleep(1)

    await msg.edit(
        embed=embed_padrao(
            'Analisando arquivo',
            (
                f'{criar_barra(30)}\n'
                'Lendo estrutura ZIP...'
            ),
            COR_INFO
        )
    )

    zip_bytes = await attach.read()

    resultado = analisar_zip(zip_bytes)

    await asyncio.sleep(1)

    await msg.edit(
        embed=embed_padrao(
            'Analisando arquivo',
            (
                f'{criar_barra(60)}\n'
                'Verificando arquivos principais...'
            ),
            COR_INFO
        )
    )

    await asyncio.sleep(1)

    if not resultado['valido']:

        await msg.edit(
            embed=embed_padrao(
                'Deploy recusado',
                '\n'.join(resultado['erros']),
                COR_ERRO
            )
        )

        return

    await msg.edit(
        embed=embed_padrao(
            'Finalizando deploy',
            (
                f'{criar_barra(90)}\n'
                'Extraindo arquivos...'
            ),
            COR_INFO
        )
    )

    caminho = os.path.join(
        PROJETOS_DIR,
        str(message.author.id),
        nome_projeto
    )

    os.makedirs(caminho, exist_ok=True)

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        zf.extractall(caminho)

    usuario['projetos'].append({
        'nome': nome_projeto,
        'principal': resultado['arquivo_principal'],
        'tamanho': resultado['tamanho_mb'],
        'pid': None,
        'status': 'parado',
        'criado': datetime.now().strftime('%d/%m/%Y %H:%M')
    })

    usuario['usado_mb'] += resultado['tamanho_mb']

    salvar_dados(dados)

    await asyncio.sleep(1)

    await msg.edit(
        embed=embed_padrao(
            'Deploy concluido',
            (
                f'{criar_barra(100)}\n\n'
                f'Projeto: **{nome_projeto}**\n'
                f'Tamanho: {mb_para_texto(resultado["tamanho_mb"])}\n'
                f'Arquivos: {resultado["total_arquivos"]}\n\n'
                f'Use:\n'
                f'`?start {nome_projeto}`'
            ),
            COR_SUCESSO
        )
    )

# ============================================================
#  START
# ============================================================

@bot.command(name='start')
async def cmd_start(ctx, nome=None):

    if not nome:

        await erro(
            ctx.channel,
            'Use: ?start <nome>'
        )

        return

    dados = carregar_dados()

    usuario = dados_usuario(
        dados,
        ctx.author.id
    )

    projeto = next(
        (
            p for p in usuario['projetos']
            if p['nome'] == nome
        ),
        None
    )

    if not projeto:

        await erro(
            ctx.channel,
            'Projeto nao encontrado.'
        )

        return

    caminho = os.path.join(
        PROJETOS_DIR,
        str(ctx.author.id),
        nome
    )

    msg = await ctx.send(
        embed=embed_padrao(
            'Inicializando',
            (
                f'Projeto: **{nome}**\n\n'
                f'{criar_barra(10)}\n'
                'Preparando ambiente...'
            ),
            COR_INFO
        )
    )

    await asyncio.sleep(1)

    await msg.edit(
        embed=embed_padrao(
            'Inicializando',
            (
                f'Projeto: **{nome}**\n\n'
                f'{criar_barra(35)}\n'
                'Criando ambiente virtual...'
            ),
            COR_INFO
        )
    )

    await asyncio.sleep(1)

    await msg.edit(
        embed=embed_padrao(
            'Inicializando',
            (
                f'Projeto: **{nome}**\n\n'
                f'{criar_barra(60)}\n'
                'Instalando dependencias...'
            ),
            COR_INFO
        )
    )

    await asyncio.sleep(1)

    await msg.edit(
        embed=embed_padrao(
            'Inicializando',
            (
                f'Projeto: **{nome}**\n\n'
                f'{criar_barra(85)}\n'
                'Iniciando processo...'
            ),
            COR_INFO
        )
    )

    pid, txt = process_manager.iniciar_bot(
        ctx.author.id,
        nome,
        caminho,
        projeto['principal']
    )

    if not pid:

        await msg.edit(
            embed=embed_padrao(
                'Falha ao iniciar',
                txt,
                COR_ERRO
            )
        )

        return

    projeto['pid'] = pid
    projeto['status'] = 'rodando'

    salvar_dados(dados)

    await msg.edit(
        embed=embed_padrao(
            'Bot iniciado',
            (
                f'Projeto: **{nome}**\n'
                f'PID: `{pid}`\n\n'
                f'{criar_barra(100)}\n'
                'Sistema online.'
            ),
            COR_SUCESSO
        )
    )

# ============================================================
#  STOP
# ============================================================

@bot.command(name='stop')
async def cmd_stop(ctx, nome=None):

    if not nome:

        await erro(
            ctx.channel,
            'Use: ?stop <nome>'
        )

        return

    dados = carregar_dados()

    usuario = dados_usuario(
        dados,
        ctx.author.id
    )

    projeto = next(
        (
            p for p in usuario['projetos']
            if p['nome'] == nome
        ),
        None
    )

    if not projeto:

        await erro(
            ctx.channel,
            'Projeto nao encontrado.'
        )

        return

    pid = projeto.get('pid')

    if not pid:

        await erro(
            ctx.channel,
            'Projeto nao esta online.'
        )

        return

    ok, txt = process_manager.parar_bot(pid)

    projeto['pid'] = None
    projeto['status'] = 'parado'

    salvar_dados(dados)

    if ok:

        await ctx.send(
            embed=embed_padrao(
                'Bot parado',
                f'Projeto **{nome}** finalizado.',
                COR_SUCESSO
            )
        )

    else:

        await erro(
            ctx.channel,
            txt
        )

# ============================================================
#  LOGS
# ============================================================

@bot.command(name='logs')
async def cmd_logs(ctx, nome=None):

    if not nome:

        await erro(
            ctx.channel,
            'Use: ?logs <nome>'
        )

        return

    dados = carregar_dados()

    usuario = dados_usuario(
        dados,
        ctx.author.id
    )

    projeto = next(
        (
            p for p in usuario['projetos']
            if p['nome'] == nome
        ),
        None
    )

    if not projeto:

        await erro(
            ctx.channel,
            'Projeto nao encontrado.'
        )

        return

    pid = projeto.get('pid')

    if not pid:

        await erro(
            ctx.channel,
            'Projeto offline.'
        )

        return

    texto, erro_logs = process_manager.obter_logs(pid)

    if erro_logs:

        await erro(
            ctx.channel,
            erro_logs
        )

        return

    embed = embed_padrao(
        f'Logs - {nome}',
        f'```ansi\n{texto}\n```',
        COR_INFO
    )

    await ctx.send(embed=embed)

# ============================================================
#  STATUS
# ============================================================

@bot.command(name='status')
async def cmd_status(ctx):

    dados = carregar_dados()

    usuario = dados_usuario(
        dados,
        ctx.author.id
    )

    embed = embed_padrao(
        f'Status de {ctx.author.display_name}',
        '',
        COR_INFO
    )

    if not usuario['projetos']:

        embed.description = 'Nenhum projeto encontrado.'

        await ctx.send(embed=embed)

        return

    for p in usuario['projetos']:

        status = 'PARADO'

        if p.get('pid'):

            online, _ = process_manager.status_bot(
                p['pid']
            )

            if online:
                status = 'ONLINE'

        embed.add_field(
            name=p['nome'],
            value=(
                f'Status: {status}\n'
                f'Tamanho: {mb_para_texto(p["tamanho"])}\n'
                f'Criado: {p["criado"]}'
            ),
            inline=False
        )

    await ctx.send(embed=embed)

# ============================================================
#  AJUDA
# ============================================================

@bot.command(name='ajuda')
async def cmd_ajuda(ctx):

    embed = embed_padrao(
        'Central de comandos',
        '',
        COR_INFO
    )

    embed.add_field(
        name='Hospedagem',
        value=(
            '`?up`\n'
            '`?start <nome>`\n'
            '`?stop <nome>`\n'
            '`?logs <nome>`\n'
            '`?status`'
        ),
        inline=False
    )

    embed.add_field(
        name='Sistema',
        value=(
            '`?ajuda`\n'
            '`?planos`'
        ),
        inline=False
    )

    await ctx.send(embed=embed)

# ============================================================
#  PLANOS
# ============================================================

@bot.command(name='planos')
async def cmd_planos(ctx):

    embed = embed_padrao(
        'Planos disponiveis',
        '',
        COR_INFO
    )

    for nome, info in PLANOS.items():

        embed.add_field(
            name=nome.upper(),
            value=info['descricao'],
            inline=False
        )

    await ctx.send(embed=embed)

# ============================================================
#  ERROS
# ============================================================

@bot.event
async def on_command_error(ctx, error):

    if isinstance(error, commands.CommandNotFound):
        return

    if isinstance(error, commands.MissingPermissions):

        await erro(
            ctx.channel,
            'Voce nao tem permissao.'
        )

        return

    print(error)

    await erro(
        ctx.channel,
        str(error)
    )

# ============================================================
#  START BOT
# ============================================================

if __name__ == '__main__':

    if TOKEN == 'SEU_TOKEN_AQUI':

        print()
        print('CONFIGURE O TOKEN')
        print()

    else:

        print()
        print('INICIANDO BOT...')
        print()

        bot.run(TOKEN)
