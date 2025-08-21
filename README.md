# Bot de Monitoramento de External Texts

Este bot do Discord monitora alterações nos arquivos de texto externos do Habbo Hotel.

## Configuração

1. Instale as dependências:

Para a versão Python:

```bash
pip install -r requirements.txt
```

Para a versão Node.js:

```bash
npm install
```

2. Crie um arquivo `.env` na raiz do projeto com as seguintes variáveis:

```
DISCORD_TOKEN=seu_token_aqui
DISCORD_CHANNEL_ID=id_do_canal_aqui
```

3. Para obter o token do bot:

   - Acesse o [Portal de Desenvolvedores do Discord] (https://discord.com/developers/applications)
   - Crie uma nova aplicação
   - Vá para a seção "Bot"
   - Clique em "Add Bot"
   - Copie o token e cole no arquivo `.env`

4. Para obter o ID do canal:
   - Ative o modo desenvolvedor no Discord
   - Clique com o botão direito no canal onde o bot deve enviar as mensagens
   - Selecione "Copiar ID"
   - Cole o ID no arquivo `.env`

## Executando o Bot

Para a versão Python:

```bash
python bot.py
```

Para a versão Node.js:

```bash
npm start
```

## Funcionalidades

- Monitora alterações nos arquivos de texto externos
- Envia notificações no canal do Discord quando detecta alterações
- Verifica as alterações a cada 5 minutos (!!!!!!!)
- Exibe o hash MD5 do conteúdo antes e depois da alteração

## Observações IMPORTANTES!!!

- O bot precisa ter permissões para enviar mensagens no canal especificado
- Certifique-se de que o bot está online e tem acesso ao canal
- As alterações são detectadas através de comparação de hashes MD5 do conteúdo
- Escolha a versão (Python ou Node.js) que melhor se adequa ao seu ambiente
