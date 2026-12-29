# Criando a skill e a Lambda

[English](setup.md) | **Português**

O HA2Alexa roda dentro do Home Assistant. Para a Alexa chegar até ele, você precisa de duas coisas suas, criadas uma única vez: uma skill Smart Home na Amazon e uma pequena função Lambda na AWS, que repassa os pedidos.

```
Echo → Alexa → sua skill → sua Lambda → Home Assistant (HA2Alexa)
```

As telas da Amazon mudam de vez em quando. A [documentação do Home Assistant](https://www.home-assistant.io/integrations/alexa.smart_home/) traz os mesmos passos com mais detalhes; pule a parte do `configuration.yaml`.

## Antes de começar

- Home Assistant acessível pela internet em **HTTPS, na porta 443**, com certificado válido (não autoassinado).
- Uma conta de desenvolvedor da Amazon, com a **mesma conta Amazon dos seus Echo**.
- Uma conta na AWS.

## 1. Crie a skill

1. No [console de desenvolvedor da Alexa](https://developer.amazon.com/alexa/console/ask), crie uma skill. Escolha o idioma, o modelo **Smart Home** e **Provision your own**.
2. Mantenha a versão **v3** e copie o **Skill ID**. Deixe a página aberta.

## 2. Crie a Lambda

1. No console da AWS, escolha a região conforme o idioma da skill:

   | Idioma | Região |
   |---|---|
   | Português (BR), inglês (EUA, Canadá) | US East (N. Virginia) `us-east-1` |
   | Inglês (Reino Unido, Índia), alemão, espanhol (Espanha), francês (França) | EU (Ireland) `eu-west-1` |
   | Japonês, inglês (Austrália) | US West (Oregon) `us-west-2` |

   Para outros idiomas, veja a [documentação oficial](https://www.home-assistant.io/integrations/alexa.smart_home/). Na região errada, o gatilho da Alexa não funciona.
2. Crie uma função **do zero** (Author from scratch) com o Python 3 mais recente. A permissão básica que a AWS sugere é suficiente.
3. **Add trigger → Alexa → Alexa Smart Home** e cole o Skill ID.
4. Troque o código pelo de [`lambda/lambda_function.py`](../lambda/lambda_function.py) e clique em **Deploy**.
5. Em **Configuration → Environment variables**, adicione:

   | Key | Value |
   |---|---|
   | `HA_URL` | O endereço do seu Home Assistant, como `https://ha.exemplo.com` |
   | `HA_TOKEN` | Opcional, melhor não usar. Token de longa duração usado em todos os pedidos, no lugar do token do usuário vinculado |

6. Em **Configuration → General configuration**, defina o timeout em **10 segundos**. O padrão de 3 pode ser pouco.
7. Copie o **ARN** da função, no topo da página.

## 3. Ligue a skill à Lambda

1. Na skill, cole o ARN em **Default endpoint** e salve.
2. Em **Account linking**, preencha:

   | Campo | Valor |
   |---|---|
   | Authorization URI | `https://ha.exemplo.com/auth/authorize` |
   | Access token URI | `https://ha.exemplo.com/auth/token` |
   | Client ID | `https://pitangui.amazon.com/` para Brasil e EUA, `https://layla.amazon.com/` para Europa, `https://alexa.amazon.co.jp/` para Japão e Austrália (não confirmado). Mantenha a barra final |
   | Client secret | Qualquer texto, o Home Assistant ignora |
   | Authentication scheme | Credentials in request body |
   | Scope | `smart_home` |

3. Em **Build → Permissions**, ligue **Send Alexa Events** e copie o client ID (`amzn1.application-oa2-client.…`) e o secret que aparecem em **Alexa Skill Messaging**. São estes que o HA2Alexa pede, não os do Account linking.

## 4. Configure o HA2Alexa

1. Instale, adicione a integração e cole o client ID e o secret do passo anterior.
2. Escolha as entidades no painel **Alexa**.
3. Crie no Home Assistant um usuário só para a Alexa, sem administrador e com acesso permitido de fora da rede local.

## 5. Ative a skill

1. No app da Alexa, vá em **Mais → Skills e jogos → Suas skills → Dev**, abra a skill e ative.
2. Entre com o usuário criado para a Alexa.
3. No painel, toque em **Reenviar tudo**. "Tudo reenviado à Alexa" significa que está tudo funcionando.

## Se algo falhar

**Onde olhar:** na Lambda, em **Monitor → View CloudWatch logs**. Cada pedido deixa uma linha, sem tokens. No Home Assistant, veja **Configurações → Reparos** e o aviso no topo do painel Alexa.

| Sintoma | Causa |
|---|---|
| `HTTP 401` no log da Lambda | O token foi recusado. Desative e ative a skill |
| `CERTIFICATE_VERIFY_FAILED` | O certificado do seu endereço é inválido ou está incompleto |
| `could not reach Home Assistant` | `HA_URL` errada ou firewall no caminho |
| Nenhuma linha | Gatilho, região ou ARN errado |
| A voz funciona, mas as mudanças não chegam à Alexa | O Home Assistant não alcança `api.amazonalexa.com` ou `api.amazon.com`. Confira o firewall e os bloqueadores de DNS |
| A voz funciona, mas o painel pede para revincular a skill | A autorização nunca chegou, veja abaixo |

**Autorização que nunca chega.** Quando a skill é ativada, a Alexa envia um pedido `AcceptGrant`, que a Lambda precisa repassar. Alguns scripts respondem por conta própria: a vinculação parece funcionar, mas o Home Assistant nunca é autorizado. Para conferir, abra **Ferramentas de desenvolvedor → Eventos** no Home Assistant, escute `alexa_smart_home` e ative a skill de novo. Precisa aparecer um evento com `name: AcceptGrant`. Se não aparecer, use a Lambda deste repositório e confirme que **Send Alexa Events** está ligado.
