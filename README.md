# Coventry CHCT Search Engine & Document Clustering System

One single web app with a landing page offering two buttons — click "Task 1" to open the

publication search engine, click "Task 2" to open the document clustering demo. Both are

served by the same running Flask process and both use MongoDB for storage:

task1_search_engine/ – A vertical/specialised search engine (like Google Scholar) that

   crawls Coventry University's PurePortal page for the **Centre for Healthcare and Community

   Transformation** (https://pureportal.coventry.ac.uk/en/organisations/centre-for-healthcare-and-community-transformation/),

   stores every publication in MongoDB, and lets a user search over them with a ranked,

   clickable-link results page. A scheduler re-crawls once a week automatically.

task2_clustering/ – A document clustering system (K-Means + TF-IDF) trained on ~120

   short documents spanning Economics, Entertainment and Politics, with a web UI where a

   user pastes a new document and gets back the predicted category/cluster.

Each task is implemented as a self-contained Flask Blueprint (task1_search_engine/routes.py,

task2_clustering/routes.py) mounted under /task1 and /task2 respectively by the root-level

app.py, which also serves the landing page at /. Each task can also still be run completely

standalone on its own port if you ever want that (see §6).

---

## 0. Prerequisites (Windows 10/11)

# 1. Install Python 3.11+ from:
# https://www.python.org/downloads/windows/
# During setup, tick "Add Python to PATH".

# 2. Install MongoDB Community Server 7.0 from:
# https://www.mongodb.com/try/download/community
# During setup, choose "Install MongoDB as a Service".

# 3. Optional: install MongoDB Compass from:
# https://www.mongodb.com/products/tools/compass

# Verify Python
python --version

# Check the MongoDB Windows service
Get-Service MongoDB

# If MongoDB is stopped, start it
Start-Service MongoDB

Verify MongoDB is working:

mongosh --eval "db.runCommand({ ping: 1 })"

You should see ok: 1.

Alternative: use MongoDB Atlas and place the connection string in .env as MONGO_URI=.... No application code changes are required.

---

## 1. Open the project in VS Code

Open PowerShell and go to the project folder. Example:

cd "C:\Users\YOUR_NAME\Desktop\coventry_project"
code .

Install the VS Code Python extension (ms-python.python) if needed. Select the environment later with Ctrl+Shift+P → Python: Select Interpreter.

---

## 2. Create a virtual environment (once, at the project root)

Run these commands from the project root in PowerShell:

python -m venv .venv

# If activation is blocked, allow scripts for this terminal only
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# Activate the virtual environment
..venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

When activation succeeds, (.venv) should appear at the beginning of the PowerShell prompt.

Task 1 uses your installed Google Chrome through Selenium. Selenium 4+ normally manages the matching ChromeDriver automatically, so make sure Google Chrome is installed on Windows.

---

## 3. Configure environment variables

Copy-Item .env.example .env

Edit .env if you are using MongoDB Atlas instead of local MongoDB. The defaults should work for a standard local MongoDB installation.

---

## 4. Prepare the data (do this once, before first launching the app)

### 4.1 Task 1 — crawl PurePortal into MongoDB

First try the normal crawler:

python -m task1_search_engine.run_crawler_once

About Cloudflare's "Verify you are human" check. PurePortal may show a JavaScript verification page. The crawler uses Chrome through Selenium so JavaScript can run.

If Cloudflare shows an interactive challenge, run the crawler in headed mode:

python -m task1_search_engine.run_crawler_once --headed

If the challenge keeps reappearing because Selenium is being detected as automation, attach the crawler to a normal Chrome window instead.

Windows Chrome attach method

1. Close Chrome completely:

Stop-Process -Name chrome -Force -ErrorAction SilentlyContinue

2. Launch Chrome with remote debugging enabled:

& "$env:ProgramFiles\Google\Chrome\Application\chrome.exe" `
    --remote-debugging-port=9222 `
    --user-data-dir="$env:USERPROFILE\chct_chrome_profile"

If that path does not exist, try the 32-bit Program Files path:

& "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe" `
    --remote-debugging-port=9222 `
    --user-data-dir="$env:USERPROFILE\chct_chrome_profile"

3. In the new Chrome window, visit the CHCT PurePortal page manually and complete the Cloudflare check if it appears. Leave the Chrome window open.

4. Open another PowerShell window in the project folder, activate the virtual environment, and attach the crawler:

..venv\Scripts\Activate.ps1
python -m task1_search_engine.run_crawler_once --attach

The crawler goes through the paginated CHCT PurePortal listing, extracts publication data, builds the manual TF-IDF vectors, and stores the index in MongoDB collections such as term_index and doc_vectors. Search ranking then uses cosine similarity over those stored vectors.

### 4.2 Task 2 — load the sample dataset and train the clustering model


python -m task2_clustering.build_dataset     # loads data/*.txt into MongoDB

python -m task2_clustering.train_cluster     # TF-IDF + KMeans (k=3), saves model, prints purity


(Optional) To add real, cited BBC News content on top of the bundled ~120 sample documents,

run python -m task2_clustering.fetch_bbc_rss first, then re-run the two commands above.

Citation: BBC RSS content is © BBC, sourced from https://www.bbc.co.uk/news via the

official public RSS feeds, used here strictly for non-commercial educational coursework

purposes with each document's source URL preserved.

---

## 5. Launch the app


python app.py


Open http://127.0.0.1:5000 — you'll land on a page with two buttons:

Task 1: Publication Search Engine → opens /task1/, a Google-Scholar-style search box.

  Type a query (e.g. dementia care, nursing, community health) and get ranked, clickable

  results — clicking a title opens the PurePortal publication page, clicking an author opens

  their PurePortal profile page.

Task 2: Document Clustering → opens /task2/, where you paste in a new sentence/document

  and instantly see its predicted category (Economics / Entertainment / Politics), the distance

  to each cluster centroid, and example matching training documents.

Each page has a "← Back to Home" link to return to the landing page and switch tasks.

Starting app.py also kicks off Task 1's APScheduler background job, which re-runs the

crawler automatically every 7 days for as long as the app keeps running, so the search index

stays fresh with no manual action needed. If you'd rather use Windows Task Scheduler instead of

keeping the app open 24/7, you can register a launchd/cron job that runs

python -m task1_search_engine.run_crawler_once weekly — see

task1_search_engine/README_scheduling.md.

### Running a task standalone (optional)

If you ever want just one task on its own port instead of the combined landing page:


python -m task1_search_engine.app   # Task 1 alone → http://127.0.0.1:5001

python -m task2_clustering.app      # Task 2 alone → http://127.0.0.1:5002


### Other optional entry points for Task 1


# Plain command-line search, no web UI at all

python -m task1_search_engine.cli_search

# Alternative weekly scheduler (a separate long-lived process using the

# `schedule` package, instead of the Flask app's built-in APScheduler job)

python -m task1_search_engine.scheduler_standalone


---

## 5.1 Windows Task Scheduler alternative for weekly crawling

If you do not want to leave python app.py running all the time, create a weekly task in Task Scheduler:

Open Task Scheduler from the Start menu.

Click Create Basic Task.

Name it Coventry CHCT Weekly Crawler.

Choose Weekly and select the day/time you want.

Choose Start a program.

For Program/script, use your project virtual-environment Python, for example:

C:\Users\YOUR_NAME\Desktop\coventry_project.venv\Scripts\python.exe

For Add arguments, enter:

-m task1_search_engine.run_crawler_once

For Start in, enter the project folder:

C:\Users\YOUR_NAME\Desktop\coventry_project

Finish the wizard, then right-click the new task and choose Run once to test it.

---

## 6. Project layout


coventry_project/

├── app.py                      # UNIFIED entry point: landing page + mounts both blueprints

├── templates/landing.html      # landing page with the Task 1 / Task 2 buttons

├── static/landing.css

├── requirements.txt

├── .env.example

├── task1_search_engine/            (Python package)

│   ├── config.py                  # env/config loading

│   ├── db.py                      # MongoDB connection helper

│   ├── preprocessing.py           # text cleaning/tokenising/stemming (shared logic)

│   ├── crawler.py                 # PurePortal crawler (BeautifulSoup parsing over

│   │                              #   browser-rendered HTML)

│   ├── browser_fetcher.py         # Selenium Chrome fetcher with Cloudflare challenge

│   │                              #   detection/retry + manual/attach fallbacks

│   ├── robots.py                  # robots.txt compliance check

│   ├── indexer.py                 # manual (from-scratch) TF-IDF + cosine similarity

│   │                              #   -> MongoDB `term_index` / `doc_vectors` collections

│   ├── run_crawler_once.py        # entry point: python -m task1_search_engine.run_crawler_once

│   ├── cli_search.py              # optional: plain command-line search interface

│   ├── scheduler.py               # in-app APScheduler weekly job (used by app.py)

│   ├── scheduler_standalone.py    # alternative: `schedule`-package standalone weekly job

│   ├── .browser_profile/          # (auto-created) persisted Chrome cookies/session

│   ├── search_engine.py           # TF-IDF + cosine-similarity ranking over Mongo docs

│   ├── routes.py                  # Flask Blueprint (mounted at /task1 by root app.py)

│   ├── app.py                     # optional standalone runner (own port, own landing route)

│   ├── templates/                 # task1_index.html, task1_results.html, task1_base.html

│   └── static/style.css

└── task2_clustering/                (Python package)

    ├── config.py

    ├── db.py

    ├── preprocessing.py

    ├── data/*.txt                # sample labelled documents (Economics/Entertainment/Politics)

    ├── generate_sample_data.py    # (re)generates the sample .txt files

    ├── fetch_bbc_rss.py            # optional real-data collector (BBC RSS)

    ├── build_dataset.py            # entry point: python -m task2_clustering.build_dataset

    ├── train_cluster.py            # entry point: python -m task2_clustering.train_cluster

    ├── predict.py                  # CLI predictor + predict_category() used by the UI

    ├── routes.py                   # Flask Blueprint (mounted at /task2 by root app.py)

    ├── app.py                      # optional standalone runner (own port, own landing route)

    └── templates/task2_index.html
