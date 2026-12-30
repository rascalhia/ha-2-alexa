# HA2Alexa

[English](README.md) | **Português**

[![Release](https://img.shields.io/github/v/release/rascalhia/ha-2-alexa)](https://github.com/rascalhia/ha-2-alexa/releases)
[![Validate](https://github.com/rascalhia/ha-2-alexa/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/rascalhia/ha-2-alexa/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![License](https://img.shields.io/github/license/rascalhia/ha-2-alexa)](LICENSE)

**Escolha em um painel, e não em YAML, o que a Alexa enxerga no seu Home Assistant.** Ligue as entidades, dê os nomes que você fala em voz alta, escolha o tipo e salve.

![Painel do HA2Alexa com as entidades expostas, os nomes na Alexa e os tipos](https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/panel.pt-BR.png)

O HA2Alexa substitui a seção `alexa: smart_home:` do `configuration.yaml` para quem usa uma **skill própria da Alexa com AWS Lambda**. Se você usa o Home Assistant Cloud, não precisa dele.

## Recursos

- **Tudo em um painel:** busque, filtre por tipo e exponha várias entidades de uma vez.
- **Seus nomes e tipos:** "Relé sala L1" vira "Luz da sala" e passa a responder a "acenda as luzes".
- **A Alexa é atualizada ao salvar**, sem descobrir dispositivos.
- **Mudanças de estado avisadas na hora**, venham de onde vierem: interruptor da parede, automação ou o próprio Home Assistant.
- **Nada se perde sem conexão:** a mudança que não chega à Alexa fica guardada e é reenviada, mesmo depois de reiniciar.
- **Mostra o que é novo:** entidades adicionadas ao Home Assistant esperam em uma aba própria até você expor ou ignorar.
- **Limpeza sob o seu controle:** entidades apagadas do Home Assistant ficam separadas, para você esquecer.
- **Importa o seu YAML**, inclusive filtros e globs, sem mexer na Lambda.
- **Diz o que está errado:** autorização faltando, dispositivos recusados e nomes repetidos. O que depende de você também aparece nos **Reparos** do Home Assistant.
- **Mostra onde a conexão falha:** pedidos da Alexa, autorização e avisos para a Alexa, cada um com o que fazer.

Funciona bem no celular também:

<p>
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-list.pt-BR.png" width="270" alt="Entidades expostas no celular">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-edit.pt-BR.png" width="270" alt="Expondo uma tomada como impressora">
</p>

## Como funciona

![Diagrama: os comandos de voz vão do Echo para a Alexa, sua skill, sua Lambda e o Home Assistant; as mudanças de estado vão do Home Assistant direto para a Alexa](https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/how-it-works.pt-BR.svg)

A skill e a Lambda são suas, nas suas próprias contas da Amazon. O [guia de criação](docs/setup.pt-BR.md) mostra como fazer as duas, e o [código da Lambda](lambda/lambda_function.py) está neste repositório.

## Requisitos

- Home Assistant 2026.10 ou mais recente, acessível pela internet em HTTPS
- Sua própria skill Smart Home da Alexa e a Lambda na AWS

## Instalação

[![Abrir este repositório no HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rascalhia&repository=ha-2-alexa&category=integration)

1. Use o botão acima ou, no HACS, abra o menu → **Repositórios personalizados**, cole `https://github.com/rascalhia/ha-2-alexa` e escolha o tipo **Integração**.
2. Baixe o HA2Alexa e reinicie o Home Assistant.
3. Adicione a integração: **Configurações → Dispositivos e serviços → Adicionar integração → HA2Alexa**, ou

   [![Adicionar a integração HA2Alexa](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ha2alexa)

Sem o HACS, copie `custom_components/ha2alexa` para `/config/custom_components/`.

## Quando algo muda

**A Alexa não pôde ser alcançada.** A mudança fica salva e espera. A integração tenta de novo em 1, 2, 4 minutos e assim por diante, até uma vez por hora, e também quando você salva outra coisa. O painel diz quantas mudanças estão esperando, e o aviso some sozinho.

**Você adicionou um aparelho.** As entidades dele aparecem na aba **Novos**, agrupadas por aparelho, até você expor ou ignorar. A aba traz só o que se costuma controlar por voz: interruptores, luzes, climatização, ventiladores, persianas, reprodutores de mídia, fechaduras, aspiradores, cenas, scripts e botões de alternância. O resto continua em **Todos**, inclusive o que você ignorar. Entidades sem ID único e aparelhos removidos e adicionados de novo não aparecem como novos.

**Uma entidade foi apagada do Home Assistant.** Ela vai para a aba **Não encontrados**. **Esquecer** a tira da lista e da Alexa ao salvar, e dá para desfazer até lá.

Se você usa o [Spook](https://spook.boo), ele avisa nos Reparos que a integração usa entidades que sumiram. Esqueça essas entidades no painel e salve: o aviso some sozinho.

**A Alexa recusou um dispositivo ou parou de aceitar os avisos.** Um aviso em **Configurações → Reparos** diz qual é o dispositivo ou o que fazer, sem você precisar abrir o painel para descobrir.

<p>
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-new.pt-BR.png" width="270" alt="Aba Novos, com uma entidade prestes a ser exposta e outra ignorada">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-forget.pt-BR.png" width="270" alt="Aba Não encontrados, com uma entidade prestes a ser esquecida">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-repairs.pt-BR.png" width="270" alt="Aviso nos Reparos com um dispositivo recusado pela Alexa">
</p>

## Está conectado?

A aba **Conexão** acompanha o caminho nos dois sentidos e diz o que fazer quando uma parte falha:

- **Alexa → Home Assistant:** quando chegou o último pedido.
- **Autorização da Alexa:** se ela chegou. Uma Lambda que não a repassa aparece aqui.
- **Home Assistant → Alexa:** se todas as mudanças chegaram, e qual endereço pode estar bloqueado.

Abaixo ficam os últimos 50 comandos, com o motivo quando nada aconteceu, como um dispositivo que estava indisponível ou não está mais exposto. O sinal de certo quer dizer que o Home Assistant aceitou o comando, não que a luz acendeu.

<p>
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-connection.pt-BR.png" width="270" alt="Aba Conexão com um endereço bloqueado e os últimos comandos">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-no-authorization.pt-BR.png" width="270" alt="Aba Conexão avisando que a autorização nunca chegou">
</p>

**Privacidade:** os comandos revelam quando há gente em casa e o que fazem. Eles ficam só na memória, somem ao reiniciar o Home Assistant e não entram no arquivo de diagnóstico. Só administradores podem vê-los.

## Migração do YAML

Se o seu YAML tem uma seção `alexa: smart_home:`, a integração oferece a importação.

<img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/import.pt-BR.png" width="560" alt="Janela Importar do YAML, avisando que 9 dispositivos serão importados">

1. Ao adicionar a integração, escolha **Importar do YAML**. Os globs viram uma lista de entidades, com nomes, tipos e credenciais.
2. A integração fica **em espera** enquanto o YAML existir. Confira a lista no painel **Alexa**.
3. Remova (ou comente) só a seção `smart_home:` e reinicie.

O endereço (`/api/alexa/smart_home`), os identificadores dos dispositivos e a autorização da Alexa são os mesmos: a Lambda não muda e nada precisa ser redescoberto. Para voltar, restaure o YAML e reinicie.

## Começando do zero

Antes, você precisa da sua própria skill Smart Home e da Lambda: o [guia de criação](docs/setup.pt-BR.md) cobre as duas, e o [código da Lambda](lambda/lambda_function.py) está neste repositório. Se você já tem as duas, nesta ordem:

1. No [console de desenvolvedor da Alexa](https://developer.amazon.com/alexa/console/ask), abra sua skill, vá em **Build → Permissions** e ligue **Send Alexa Events**. O client ID (`amzn1.application-oa2-client.…`) e o secret aparecem em **Alexa Skill Messaging**. Não são os valores da vinculação de conta.
2. Adicione a integração HA2Alexa e cole os dois.
3. Escolha as entidades no painel **Alexa**.
4. Por último, ative a skill no app da Alexa e entre com o login do Home Assistant. Se ela já estava ativa, desative e ative de novo: é só nessa hora que a Alexa autoriza os avisos. Isso pode esvaziar grupos e rotinas.

**Dica:** no passo 4, entre com um usuário do Home Assistant criado só para a Alexa, sem administrador. Não o restrinja à rede local, porque a Lambda chega de fora.

## Bom saber

- Com client ID e secret, as mudanças vão para a Alexa ao salvar, e "descobrir dispositivos" não acha nada novo porque o dispositivo já está lá. Sem eles, diga "Alexa, descobrir dispositivos".
- Desligar um dispositivo no painel o remove da Alexa, inclusive de grupos e rotinas.
- Não há globs: uma entidade nova precisa ser ligada no painel.
- O tipo muda como a Alexa apresenta e agrupa o dispositivo, não o que ele sabe fazer.
- Renomear um `entity_id` mantém nome e tipo, mas a Alexa o trata como dispositivo novo.
- As credenciais ficam em `.storage`, como nas demais integrações.

A integração reutiliza classes internas do `alexa` do Home Assistant, que podem mudar entre versões. Testada na 2026.10.4 e na 2026.12.3.

## Problemas comuns

Comece pela aba **Conexão**: ela diz qual parte está falhando.

- **"A Alexa ainda não autorizou os avisos automáticos"** (`INVALID_ACCESS_TOKEN_EXCEPTION`): desative e ative a skill no app da Alexa e toque em **Reenviar tudo**. Se voltar, a sua Lambda provavelmente não repassa o `AcceptGrant`: veja o [guia](docs/setup.pt-BR.md#se-algo-falhar).
- **"Error calling LWA to get auth token"** no log: em geral, client ID ou secret errado. Copie os dois de novo, corrija em **Reconfigurar** e ative a skill outra vez. Já "Timeout calling LWA" é problema de rede.
- **"A Alexa parou de aceitar os avisos"** nos Reparos: primeiro toque em **Reenviar tudo** no painel. Só se falhar, desative e ative a skill. Aparece quando a Alexa recusa a autorização ou depois de uma hora sem conseguir renová-la.
- **"N mudanças ainda não chegaram à Alexa"**: a Alexa não pôde ser alcançada, e no começo não é preciso fazer nada. Se passar de uma hora, confira se o Home Assistant alcança `api.amazonalexa.com` e `api.amazon.com`, inclusive em bloqueadores de DNS como o AdGuard Home ou o Pi-hole. **Reenviar tudo** tenta na hora.
- **"A Alexa recusou…"**, no painel ou nos Reparos: o painel marca o dispositivo e o log mostra o que foi enviado sobre ele. Os outros não são afetados. Entidades que a Alexa nunca aceita, como um número com passo 0, ficam fora da lista.
- **O painel continua em espera**: `alexa: smart_home:` ainda está no YAML, ou faltou reiniciar.

Ainda com problema? [Abra uma issue](https://github.com/rascalhia/ha-2-alexa/issues) com as linhas do log que citam `alexa`. Não inclua tokens, secrets nem o seu endereço.

## Testes

`tests/setup.sh && pytest` (Python 3.14). Para testar outro Home Assistant, use `tests/setup.sh beta`, `dev` ou uma versão, como `2026.12.4`. Todos rodam todos os dias no GitHub.

## Licença

[MIT](LICENSE). Este projeto não é afiliado à Amazon nem ao Home Assistant.
