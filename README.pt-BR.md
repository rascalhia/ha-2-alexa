# HA2Alexa

[English](README.md) | **Português**

Escolha pela interface do Home Assistant o que a sua skill própria da Alexa enxerga: quais entidades, com que nome e de que tipo. Substitui a seção `alexa: smart_home:` do `configuration.yaml`.

Para quem já usa (ou vai criar) a [skill própria com AWS Lambda](https://www.home-assistant.io/integrations/alexa.smart_home/). A integração não cria a skill nem a Lambda, e não serve para quem usa o Home Assistant Cloud.

## Instalação

1. HACS → menu → **Repositórios personalizados** → cole `https://github.com/rascalhia/ha-2-alexa`, tipo **Integração**. Ou copie `custom_components/ha2alexa` para `/config/custom_components/`.
2. Reinicie o Home Assistant.
3. **Configurações → Dispositivos e serviços → Adicionar integração → HA2Alexa**.

## Começando do zero

Antes, você precisa da sua própria skill Smart Home e da Lambda: o [guia de criação](docs/setup.pt-BR.md) cobre as duas, e o [código da Lambda](lambda/lambda_function.py) está neste repositório. Se você já tem as duas, nesta ordem:

1. No [console de desenvolvedor da Alexa](https://developer.amazon.com/alexa/console/ask), abra sua skill, vá em **Build → Permissions** e ligue **Send Alexa Events**. O client ID (`amzn1.application-oa2-client.…`) e o secret aparecem em **Alexa Skill Messaging**. Não são os valores da vinculação de conta.
2. Adicione a integração HA2Alexa e cole os dois.
3. Escolha as entidades no painel **Alexa**.
4. Por último, ative a skill no app da Alexa e entre com o login do Home Assistant. Se ela já estava ativa, desative e ative de novo: é só nessa hora que a Alexa autoriza os avisos. Isso pode esvaziar grupos e rotinas.

**Dica:** no passo 4, entre com um usuário do Home Assistant criado só para a Alexa, sem administrador. Não o restrinja à rede local, porque a Lambda chega de fora.

## Migração do YAML

1. Ao adicionar a integração, escolha **Importar do YAML**. Os globs viram uma lista de entidades, com nomes, tipos e credenciais.
2. A integração fica **em espera** enquanto o YAML existir. Confira a lista no painel **Alexa**.
3. Remova (ou comente) só a seção `smart_home:` e reinicie.

O endereço (`/api/alexa/smart_home`), os identificadores dos dispositivos e a autorização da Alexa são os mesmos: a Lambda não muda e nada precisa ser redescoberto. Para voltar, restaure o YAML e reinicie.

## Bom saber

- Com client ID e secret, as mudanças vão para a Alexa ao salvar, e "descobrir dispositivos" não acha nada novo porque o dispositivo já está lá. Sem eles, diga "Alexa, descobrir dispositivos".
- Desligar um dispositivo no painel o remove da Alexa, inclusive de grupos e rotinas.
- Não há globs: uma entidade nova precisa ser ligada no painel.
- O tipo muda como a Alexa apresenta e agrupa o dispositivo, não o que ele sabe fazer.
- Renomear um `entity_id` mantém nome e tipo, mas a Alexa o trata como dispositivo novo.
- As credenciais ficam em `.storage`, como nas demais integrações.

A integração reutiliza classes internas do `alexa` do Home Assistant, que podem mudar entre versões. Testada na 2026.10.4 e na 2026.12.3.

## Problemas comuns

- **"A Alexa ainda não autorizou os avisos automáticos"** (`INVALID_ACCESS_TOKEN_EXCEPTION`): desative e ative a skill no app da Alexa e toque em **Reenviar tudo**. Se voltar, a sua Lambda provavelmente não repassa o `AcceptGrant`: veja o [guia](docs/setup.pt-BR.md#se-algo-falhar).
- **"Error calling LWA to get auth token"** no log: em geral, client ID ou secret errado. Copie os dois de novo, corrija em **Reconfigurar** e ative a skill outra vez. Já "Timeout calling LWA" é problema de rede.
- **"A Alexa recusou…"**: o painel marca o dispositivo e o log mostra o que foi enviado sobre ele. Os outros não são afetados. Entidades que a Alexa nunca aceita, como um número com passo 0, ficam fora da lista.
- **O painel continua em espera**: `alexa: smart_home:` ainda está no YAML, ou faltou reiniciar.

## Testes

`tests/setup.sh && pytest` (Python 3.14)

## Licença

[MIT](LICENSE)
