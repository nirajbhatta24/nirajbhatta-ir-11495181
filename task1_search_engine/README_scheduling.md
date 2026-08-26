# Alternative: scheduling the weekly crawl with macOS `launchd`

The Flask app already runs a weekly crawl automatically via APScheduler while
it's running (see `scheduler.py`). If you'd prefer the crawl to run even when
the Flask app / your Mac isn't actively serving the UI, use `launchd`:

1. Find your venv's python path:
   ```bash
   source ../.venv/bin/activate  # from task1_search_engine/
   which python
   # e.g. /Users/you/coventry_project/.venv/bin/python
   ```

2. Create `~/Library/LaunchAgents/com.chct.crawler.plist`:
   ```xml
   <?xml version="1.0" encoding="UTF-8"?>
   <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
     "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
   <plist version="1.0">
   <dict>
       <key>Label</key><string>com.chct.crawler</string>
       <key>ProgramArguments</key>
       <array>
           <string>/Users/you/coventry_project/.venv/bin/python</string>
           <string>-m</string>
           <string>task1_search_engine.run_crawler_once</string>
       </array>
       <key>WorkingDirectory</key><string>/Users/you/coventry_project</string>
       <key>StartInterval</key><integer>604800</integer> <!-- 7 days in seconds -->
       <key>StandardOutPath</key><string>/tmp/chct_crawler.log</string>
       <key>StandardErrorPath</key><string>/tmp/chct_crawler.err</string>
   </dict>
   </plist>
   ```
   Note `WorkingDirectory` is set to the project root — that's needed for `python -m
   task1_search_engine.run_crawler_once` to resolve the package correctly.

3. Load it:
   ```bash
   launchctl load ~/Library/LaunchAgents/com.chct.crawler.plist
   ```

That's it — macOS will now run the crawler once a week, independent of
whether the Flask app is open.

**A note on Cloudflare:** this scheduled job always runs headless. If Coventry's Cloudflare
protection ever shows an interactive challenge that can't clear itself automatically, the run
will stop safely (see `browser_fetcher.py`) and log a message in `/tmp/chct_crawler.err` asking
you to run `python -m task1_search_engine.run_crawler_once --headed` once by hand to refresh
the verified session — after that, the scheduled headless job will resume working on its own.

