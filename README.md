# Give Your Django App's Agent Long-Term Memory

This repository holds the complete code for the DataCamp tutorial *Give Your Django App's Agent Long-Term Memory*. Ivy, a support assistant for the fictional Juniper & Pine store, remembers each visitor across chats. Visitors can see what is saved about them and delete it.

| Folder | What it contains |
| --- | --- |
| `django-site/` | The chat page, visitor IDs, the privacy page, and six help articles. |
| `agents/django-assistant/` | Ivy's system prompt, search tool, and memory loading. |
| `project-config.yaml` | The memory service settings. |

## Prerequisites

- Git and Python 3.12 or later
- A [MongoDB Atlas project](https://www.mongodb.com/cloud/atlas/register) with an M10 cluster or higher, which Atlas bills while it exists
- The [Agent Engine CLI](https://www.mongodb.com/docs/agentengine/build/install-authenticate/), installed and signed in
- An [OpenRouter API key](https://openrouter.ai/settings/keys) with credits
- A [Voyage AI API key](https://www.mongodb.com/docs/voyageai/)

On Windows, run the commands in Windows Subsystem for Linux (WSL).

A smaller cluster will not work. The app uses one search index and the memory service needs ten, while a Flex cluster allows ten in total.

## Set Up Django and Load the Articles

In Atlas, create a database user under **SECURITY > Database & Network Access > Database Users**. Add your current IP address under **SECURITY > Database & Network Access > IP Access List**. Copy the cluster's Python driver connection string.

Clone the repository and install the dependencies:

```bash
git clone https://github.com/activus-d/mongodb-django-agent-memory-full-code.git
cd mongodb-django-agent-memory-full-code/django-site
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `MONGODB_URI` in `django-site/.env` to your connection string. Leave the four `AE_` entries blank until you create the service account.

Create the collections and load the articles:

```bash
python manage.py migrate
python manage.py load_articles
```

In Atlas, open **DATABASE > Search & Vector Search** and check that `help_articles_search` is ready and queryable.

## Deploy Ivy to Agent Engine

Move to the agent folder and register the workspace. Select the project that holds your M10 cluster:

```bash
cd ../agents/django-assistant
agentengine init
```

Set four project secrets. `MONGODB_URI` is the same connection string, `LLM_API_KEY` is your OpenRouter key, and `VOYAGE_API_KEY` is your Voyage AI key:

```bash
agentengine secret set MONGODB_URI --project-scope
agentengine secret set LLM_API_KEY --project-scope
agentengine secret set VOYAGE_API_KEY --project-scope
agentengine secret set MONGOMEM_LLM_MAX_OUTPUT_TOKENS --project-scope
```

Enter `8000` for the last one, which raises the extraction model's output cap.

Connect the workspace to your cluster. When asked, keep the existing connection string and Voyage AI key, and approve the IP access list entries:

```bash
agentengine atlas setup
```

Check that `agentengine atlas status` shows the link as `linked` and egress sync as `ok`. The sync can take several minutes. Then store the memory settings, build, and deploy:

```bash
agentengine memory configure ../../project-config.yaml
agentengine build
agentengine deploy
```

## Connect Django to Ivy

In the Agent Engine project's **Project Settings**, turn on **Atlas service account pairing**. Create the service account that Django uses:

```bash
agentengine service-account create django-chat \
  --role PROJECT_OWNER \
  --secret-expires-in 24h \
  --json
```

Fill in `django-site/.env` from the output.

| Variable | Value |
| --- | --- |
| `AE_CLIENT_ID` | `service_account.client_id` |
| `AE_CLIENT_SECRET` | `client_secret` |
| `AE_PROJECT_ID` | `service_account.project_id` |
| `AE_WORKSPACE_ID` | `workspace_id` from `agents/django-assistant/.agentengine/state.json` |

Return to `django-site` and activate the virtual environment:

```bash
cd ../../django-site
source .venv/bin/activate
```

Start the development server. Use `--insecure` only on your own computer:

```bash
python manage.py runserver --insecure
```

## Check the Memory

Open the [chat page](http://127.0.0.1:8000/) and tell Ivy that you only buy unscented candles. Saving takes a few minutes, because it happens in the background. Then check two things:

- **Privacy choices:** the link under the chat lists what is saved about you.
- **A new chat:** ask which candle you should get. Ivy should mention unscented and say she can't see the product catalog.

`http://localhost:8000/` counts as a second visitor, because the browser keeps separate cookies for it. It should know nothing about the first one.

If the memory deploy fails or an answer ignores a saved fact, run `agentengine memory status` and `agentengine logs`. Records and failed tasks are in the `mdb_memory_<project-id>` database.

## Know the Limits

- Health details can be saved even though the chat asks visitors not to share them.
- The privacy page reads and deletes Agent Engine's databases directly, so a future release could break it.
- Details from recent messages can still be saved after a visitor deletes their data.

## Clean Up

First stop the memory service from using your key. In `project-config.yaml`, set `api_key_secret: null` under `extraction_llm` and replace the `enabled` list with `[]`. From the agent folder, apply the change:

```bash
agentengine memory configure ../../project-config.yaml
agentengine memory apply
```

Then delete the resources, using the values in `django-site/.env`. For `<context-name>`, run `agentengine context list`. Copy the `NAME` from the row whose `PROJECT` column shows your `AE_PROJECT_ID`:

```bash
agentengine workspace delete <workspace-id> --yes
agentengine service-account delete <client-id> --context <context-name>
agentengine secret delete MONGODB_URI --project-scope --context <context-name> --yes
agentengine secret delete LLM_API_KEY --project-scope --context <context-name> --yes
agentengine secret delete VOYAGE_API_KEY --project-scope --context <context-name> --yes
agentengine secret delete MONGOMEM_LLM_MAX_OUTPUT_TOKENS --project-scope --context <context-name> --yes
```

In Atlas, delete the cluster to stop its charges. Turn pairing off, and remove the IP access entries you no longer need. Revoke any API key you made only for this app.
