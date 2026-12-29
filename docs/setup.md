# Creating the skill and the Lambda

**English** | [Português](setup.pt-BR.md)

HA2Alexa runs inside Home Assistant. For Alexa to reach it you need two things of your own, both created once: a Smart Home skill at Amazon and a small Lambda function at AWS that forwards requests.

```
Echo → Alexa → your skill → your Lambda → Home Assistant (HA2Alexa)
```

Console screens change from time to time. The [Home Assistant documentation](https://www.home-assistant.io/integrations/alexa.smart_home/) covers the same steps in more detail; skip its `configuration.yaml` part.

## Before you start

- Home Assistant reachable from the internet over **HTTPS on port 443**, with a valid certificate (not self-signed).
- An Amazon developer account, signed in with the **same Amazon account as your Echo devices**.
- An AWS account.

## 1. Create the skill

1. In the [Alexa developer console](https://developer.amazon.com/alexa/console/ask), create a skill. Choose your language, the **Smart Home** model and **Provision your own**.
2. Keep payload version **v3** and copy the **Skill ID**. Leave the page open.

## 2. Create the Lambda

1. In the AWS console, pick the region that matches the language of your skill:

   | Language | Region |
   |---|---|
   | Portuguese (BR), English (US, CA) | US East (N. Virginia) `us-east-1` |
   | English (UK, IN), German, Spanish (ES), French (FR) | EU (Ireland) `eu-west-1` |
   | Japanese, English (AU) | US West (Oregon) `us-west-2` |

   For any other language, see the [official documentation](https://www.home-assistant.io/integrations/alexa.smart_home/). In the wrong region the Alexa trigger does not work.
2. Create a function **from scratch** with the latest Python 3 runtime. The basic role that AWS offers is enough.
3. **Add trigger → Alexa → Alexa Smart Home** and paste the Skill ID.
4. Replace the code with [`lambda/lambda_function.py`](../lambda/lambda_function.py) and click **Deploy**.
5. In **Configuration → Environment variables**, add:

   | Key | Value |
   |---|---|
   | `HA_URL` | Your Home Assistant address, such as `https://ha.example.com` |
   | `HA_TOKEN` | Optional, better left out. A long-lived token used for every request instead of the linked user's |

6. In **Configuration → General configuration**, set the timeout to **10 seconds**. The default of 3 can be too short.
7. Copy the function's **ARN**, at the top of the page.

## 3. Connect the skill to the Lambda

1. In the skill, paste the ARN as the **Default endpoint** and save.
2. In **Account linking**, fill in:

   | Field | Value |
   |---|---|
   | Authorization URI | `https://ha.example.com/auth/authorize` |
   | Access token URI | `https://ha.example.com/auth/token` |
   | Client ID | `https://pitangui.amazon.com/` for Brazil and the US, `https://layla.amazon.com/` for Europe, `https://alexa.amazon.co.jp/` for Japan and Australia (not confirmed). Keep the final slash |
   | Client secret | Any text, Home Assistant ignores it |
   | Authentication scheme | Credentials in request body |
   | Scope | `smart_home` |

3. In **Build → Permissions**, turn on **Send Alexa Events** and copy the client ID (`amzn1.application-oa2-client.…`) and secret that appear under **Alexa Skill Messaging**. These are the ones HA2Alexa asks for, not the account linking ones.

## 4. Configure HA2Alexa

1. Install it, add the integration and paste the client ID and secret from the previous step.
2. Choose the entities in the **Alexa** panel.
3. Create a Home Assistant user just for Alexa, without administrator rights and allowed to sign in from outside the local network.

## 5. Enable the skill

1. In the Alexa app, go to **More → Skills & Games → Your Skills → Dev**, open the skill and enable it.
2. Sign in with the user created for Alexa.
3. In the panel, tap **Resend all**, then open the **Connection** tab. Three check marks mean it all works.

## If something fails

**Where to look:** first, the **Connection** tab in the Alexa panel, which says which part is failing. If it says that no request has arrived, look in the Lambda, **Monitor → View CloudWatch logs**. Every request leaves one line, without tokens.

| Symptom | Cause |
|---|---|
| `HTTP 401` in the Lambda log | The token was refused. Disable and enable the skill |
| `CERTIFICATE_VERIFY_FAILED` | Your address has an invalid or incomplete certificate |
| `could not reach Home Assistant` | Wrong `HA_URL`, or a firewall in the way |
| No line at all | The trigger, the region or the ARN is wrong |
| Voice works, but changes do not reach Alexa | Home Assistant cannot reach `api.amazonalexa.com` or `api.amazon.com`. Check the firewall and DNS blockers |
| Voice works, but the panel asks to link the skill again | The authorization never arrived, see below |

**Authorization that never arrives.** When the skill is enabled, Alexa sends an `AcceptGrant` request that the Lambda must forward. Some scripts answer it themselves: linking seems to work, but Home Assistant is never authorized. The **Connection** tab then says that requests arrive but the authorization never did. If enabling the skill again does not change that, use the Lambda from this repository and confirm that **Send Alexa Events** is on.
