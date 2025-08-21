import discord
from discord.ext import commands, tasks
import requests
import json
import os
from dotenv import load_dotenv
import hashlib
from datetime import datetime
import difflib
import asyncio

# Carrega as variáveis de ambiente
load_dotenv()

# Configuração do bot com todas as intents necessárias
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

# Configuração do servidor
GUILD_ID = int(os.getenv('DISCORD_GUILD_ID'))  # ID do seu servidor

# URLs para monitorar
URLS = [
    "https://origins-gamedata.habbo.com.br/external_texts/1",
    "https://origins-gamedata.habbo.com/external_texts/1"
]

# Dicionário para armazenar os hashes anteriores
previous_hashes = {}

def get_content_hash(url):
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return hashlib.md5(response.content).hexdigest()
        return None
    except Exception as e:
        print(f"Erro ao acessar {url}: {str(e)}")
        return None

def format_content(content):
    """Formata o conteúdo para comparação"""
    # Divide o conteúdo em linhas e ordena
    lines = content.strip().split('\n')
    # Remove linhas vazias e ordena
    lines = [line.strip() for line in lines if line.strip()]
    return '\n'.join(sorted(lines))

@bot.event
async def on_ready():
    print(f'Bot está online como {bot.user.name}')
    print("Iniciando sincronização dos comandos...")
    
    try:
        # Limpa todos os comandos existentes
        bot.tree.clear_commands(guild=None)
        print("Comandos existentes foram limpos")
        
        # Sincroniza os comandos para o servidor específico
        print(f"Sincronizando comandos para o servidor {GUILD_ID}...")
        guild = discord.Object(id=GUILD_ID)
        synced = await bot.tree.sync(guild=guild)
        print(f"Sincronizados {len(synced)} comandos para o servidor")
        
        # Lista os comandos sincronizados
        print("\nComandos sincronizados:")
        for cmd in synced:
            print(f"- /{cmd.name}: {cmd.description}")
            
    except Exception as e:
        print(f"Erro ao sincronizar comandos: {e}")
        print("Tentando sincronizar novamente em 5 segundos...")
        await asyncio.sleep(5)
        try:
            guild = discord.Object(id=GUILD_ID)
            synced = await bot.tree.sync(guild=guild)
            print(f"Sincronizados {len(synced)} comandos na segunda tentativa")
        except Exception as e:
            print(f"Erro na segunda tentativa: {e}")
    
    check_changes.start()

@check_changes.before_loop
async def before_check_changes():
    await bot.wait_until_ready()
    print("Bot pronto, iniciando monitoramento...")

@tasks.loop(minutes=5)
async def check_changes():
    try:
        channel_id = int(os.getenv('DISCORD_CHANNEL_ID'))
        channel = bot.get_channel(channel_id)
        
        if not channel:
            print(f"Canal não encontrado! ID: {channel_id}")
            return
        
        print(f"Verificando mudanças às {datetime.now()}...")

        for url in URLS:
            try:
                current_hash = get_content_hash(url)
                
                if current_hash is None:
                    continue

                if url not in previous_hashes:
                    previous_hashes[url] = current_hash
                    continue

                if current_hash != previous_hashes[url]:
                    print(f"Mudança detectada em {url}!")
                    # Obtém o conteúdo atual para comparação
                    current_response = requests.get(url, timeout=30)
                    if current_response.status_code != 200:
                        print(f"Erro ao obter conteúdo atual: {current_response.status_code}")
                        continue
                    
                    # Obtém o conteúdo anterior (se disponível)
                    old_content = ""
                    if os.path.exists('external_texts.json.bak'):
                        with open('external_texts.json.bak', 'r', encoding='utf-8') as f:
                            old_content = f.read()
                    
                    # Formata os conteúdos para comparação
                    current_formatted = format_content(current_response.text)
                    old_formatted = format_content(old_content) if old_content else ""
                    
                    # Compara as diferenças
                    diff = list(difflib.unified_diff(
                        old_formatted.splitlines() if old_formatted else [],
                        current_formatted.splitlines(),
                        lineterm='',
                        n=50
                    ))
                    
                    # Cria o embed com as diferenças
                    embed = discord.Embed(
                        title=" Alteração Detectada!",
                        description=f"Detectamos alterações no arquivo de texto externo do Habbo.",
                        color=discord.Color.blue(),
                        timestamp=datetime.now()
                    )
                    
                    embed.add_field(
                        name="URL",
                        value=url,
                        inline=False
                    )
                    
                    embed.add_field(
                        name="Hash Anterior",
                        value=previous_hashes[url],
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Novo Hash",
                        value=current_hash,
                        inline=True
                    )
                    
                    # Adiciona as diferenças encontradas
                    if diff:
                        diff_text = '\n'.join(diff)
                        if len(diff_text) > 1024:
                            # Se o texto for muito grande, divide em partes
                            chunks = [diff_text[i:i+1024] for i in range(0, len(diff_text), 1024)]
                            for i, chunk in enumerate(chunks):
                                embed.add_field(
                                    name=f"Diferenças (Parte {i+1})",
                                    value=f"```diff\n{chunk}\n```",
                                    inline=False
                                )
                        else:
                            embed.add_field(
                                name="Diferenças",
                                value=f"```diff\n{diff_text}\n```",
                                inline=False
                            )
                    else:
                        embed.add_field(
                            name="Diferenças",
                            value="Não foi possível determinar as diferenças específicas.",
                            inline=False
                        )
                    
                    await channel.send(embed=embed)
                    print(f"Notificação enviada para o canal {channel.name}")
                    previous_hashes[url] = current_hash
                    
                    # Atualiza o arquivo de backup
                    try:
                        with open('external_texts.json.bak', 'w', encoding='utf-8') as f:
                            f.write(current_response.text)
                    except Exception as e:
                        print(f"Erro ao atualizar backup: {e}")
                        
            except Exception as e:
                print(f"Erro ao processar URL {url}: {str(e)}")
                import traceback
                traceback.print_exc()
                continue
    
    except Exception as e:
        print(f"Erro geral no check_changes: {str(e)}")
        import traceback
        traceback.print_exc()

@bot.tree.command(
    name="compare",
    description="Compara as diferenças entre as versões do arquivo external_texts.json",
    guild=discord.Object(id=GUILD_ID)
)
async def compare_versions(interaction: discord.Interaction):
    try:
        await interaction.response.defer(ephemeral=True)

        # Obtém o conteúdo atual
        current_response = requests.get(URLS[0])
        if current_response.status_code != 200:
            await interaction.followup.send("❌ Não foi possível obter a versão atual do arquivo.", ephemeral=True)
            return

        # Verifica se existe um arquivo de backup
        if not os.path.exists('external_texts.json.bak'):
            await interaction.followup.send("❌ Não foi encontrado um arquivo de backup para comparação.", ephemeral=True)
            return

        # Lê o arquivo de backup
        with open('external_texts.json.bak', 'r', encoding='utf-8') as f:
            old_content = f.read()

        # Formata os conteúdos para comparação
        current_formatted = format_content(current_response.text)
        old_formatted = format_content(old_content)

        # Compara as diferenças
        diff = difflib.unified_diff(
            old_formatted.splitlines(),
            current_formatted.splitlines(),
            lineterm='',
            n=50
        )

        # Cria o embed com as diferenças
        embed = discord.Embed(
            title="📝 Comparação de Versões",
            description="Diferenças encontradas entre as versões:",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )

        # Formata as diferenças
        diff_text = '\n'.join(diff)
        if len(diff_text) > 1024:
            # Se o texto for muito grande, divide em partes
            chunks = [diff_text[i:i+1024] for i in range(0, len(diff_text), 1024)]
            for i, chunk in enumerate(chunks):
                embed.add_field(
                    name=f"Diferenças (Parte {i+1})",
                    value=f"```diff\n{chunk}\n```",
                    inline=False
                )
        else:
            embed.add_field(
                name="Diferenças",
                value=f"```diff\n{diff_text}\n```",
                inline=False
            )

        await interaction.followup.send(embed=embed, ephemeral=True)

    except Exception as e:
        await interaction.followup.send(f"❌ Ocorreu um erro ao comparar as versões: {str(e)}", ephemeral=True)

@bot.tree.command(
    name="test",
    description="Comando de teste simples",
    guild=discord.Object(id=GUILD_ID)
)
async def test_command(interaction: discord.Interaction):
    await interaction.response.send_message("✅ Comando de teste funcionando!", ephemeral=True)

@bot.tree.command(
    name="forcecheck",
    description="Força uma verificação manual das URLs monitoradas",
    guild=discord.Object(id=GUILD_ID)
)
async def force_check(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Executa a verificação manualmente
        await check_changes()
        await interaction.followup.send("✅ Verificação manual executada com sucesso!", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro durante a verificação: {str(e)}", ephemeral=True)

@bot.tree.command(
    name="status",
    description="Mostra o status do monitoramento",
    guild=discord.Object(id=GUILD_ID)
)
async def status_command(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    
    embed = discord.Embed(
        title="📊 Status do Monitoramento",
        color=discord.Color.green(),
        timestamp=datetime.now()
    )
    
    embed.add_field(
        name="URLs Monitoradas",
        value=f"{len(URLS)} URLs",
        inline=True
    )
    
    embed.add_field(
        name="Hashes Armazenados",
        value=f"{len(previous_hashes)} hashes",
        inline=True
    )
    
    embed.add_field(
        name="Loop Status",
        value="Ativo" if check_changes.is_running() else "Inativo",
        inline=True
    )
    
    # Testa conectividade das URLs
    url_status = []
    for url in URLS:
        try:
            response = requests.get(url, timeout=5)
            status = f"✅ {response.status_code}" if response.status_code == 200 else f"❌ {response.status_code}"
        except Exception as e:
            status = f"❌ Erro: {str(e)[:50]}"
        url_status.append(f"{url[:50]}... - {status}")
    
    embed.add_field(
        name="Status das URLs",
        value="\n".join(url_status),
        inline=False
    )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(
    name="comparetxt",
    description="Compare dois arquivos .txt enviados como anexos e veja as diferenças",
    guild=discord.Object(id=GUILD_ID)
)
async def comparetxt(interaction: discord.Interaction, arquivo1: discord.Attachment, arquivo2: discord.Attachment):
    """Compara dois arquivos .txt enviados como anexos"""
    
    # Resposta imediata
    await interaction.response.send_message("✅ Comando recebido! Processando...", ephemeral=True)
    
    try:
        # Verifica se os arquivos são .txt
        if not arquivo1.filename.lower().endswith('.txt') or not arquivo2.filename.lower().endswith('.txt'):
            await interaction.channel.send("❌ Por favor, envie apenas arquivos .txt")
            return

        # Lê os conteúdos dos arquivos
        content1 = (await arquivo1.read()).decode('utf-8').splitlines()
        content2 = (await arquivo2.read()).decode('utf-8').splitlines()

        # Faz a comparação com mais contexto
        diff = list(difflib.unified_diff(
            content1, 
            content2, 
            fromfile=arquivo1.filename, 
            tofile=arquivo2.filename, 
            lineterm='',
            n=50
        ))
        
        if not diff:
            await interaction.channel.send("✅ Nenhuma diferença encontrada entre os arquivos.")
            return

        # Monta a resposta formatada
        diff_text = '\n'.join(diff)
        
        if len(diff_text) > 1900:
            # Envia como arquivo se for muito grande
            with open('diff.txt', 'w', encoding='utf-8') as f:
                f.write(diff_text)
            await interaction.channel.send("@everyone O diff é muito grande, veja o arquivo em anexo:", file=discord.File('diff.txt'))
        else:
            await interaction.channel.send(f"@everyone\n```diff\n{diff_text}\n```")
                
    except Exception as e:
        await interaction.channel.send(f"❌ Erro ao comparar arquivos: {str(e)}")

# Inicia o bot
bot.run(os.getenv('DISCORD_TOKEN')) 