# HA2Alexa

[English](README.md) | **Português**

Escolha pela interface do Home Assistant o que a sua skill própria da Alexa enxerga: quais entidades, com que nome e de que tipo. Substitui a seção `alexa: smart_home:` do `configuration.yaml`.

Para quem já usa (ou vai criar) a [skill própria com AWS Lambda](https://www.home-assistant.io/integrations/alexa.smart_home/). A integração não cria a skill nem a Lambda, e não serve para quem usa o Home Assistant Cloud.

## Instalação

1. HACS → menu → **Repositórios personalizados** → cole `https://github.com/rascalhia/ha-2-alexa`, tipo **Integração**. Ou copie `custom_components/ha2alexa` para `/config/custom_components/`.
2. Reinicie o Home Assistant.
3. **Configurações → Dispositivos e serviços → Adicionar integração → HA2Alexa**.

## Migração do YAML

1. Ao adicionar a integração, escolha **Importar do YAML**. Os globs viram uma lista de entidades, com nomes, tipos e credenciais.
2. A integração fica **em espera** enquanto o YAML existir. Confira a lista no painel **Alexa**.
3. Remova (ou comente) só a seção `smart_home:` e reinicie.

O endereço (`/api/alexa/smart_home`), os identificadores dos dispositivos e a autorização da Alexa são os mesmos: a Lambda não muda e nada precisa ser redescoberto. Para voltar, restaure o YAML e reinicie.

## Bom saber

- Com client ID e secret, as mudanças vão para a Alexa ao salvar. Sem eles, diga "Alexa, descobrir dispositivos".
- Desligar um dispositivo no painel o remove da Alexa, inclusive de grupos e rotinas.
- Não há globs: uma entidade nova precisa ser ligada no painel.
- O tipo muda como a Alexa apresenta e agrupa o dispositivo, não o que ele sabe fazer.
- Renomear um `entity_id` mantém nome e tipo, mas a Alexa o trata como dispositivo novo.
- As credenciais ficam em `.storage`, como nas demais integrações.

A integração reutiliza classes internas do `alexa` do Home Assistant, que podem mudar entre versões. Testada na 2026.10.4 e na 2026.12.3.

## Testes

`pip install pytest-homeassistant-custom-component home-assistant-frontend && pytest`

## Licença

[MIT](LICENSE)
