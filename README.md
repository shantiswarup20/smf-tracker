# SMF Tracker public dashboard
Read-only daily SMF score matrix and green-streak investment research.

Run: `pip install -r requirements.txt`, then `streamlit run streamlit_app.py`.

Deploy this folder as its own GitHub repository to Streamlit Community Cloud.
Entry file: `streamlit_app.py`, Python 3.12. Set the app to public.

This folder contains a dated bounded export and derived research files. It does not
contain the market database, raw archive, Google credentials or private configuration.
The daily export must be republished when updated. Hosting does not activate or
replace the laptop updater. Research results are frozen at their stated cutoff.

Index filters use current constituents, not verified historical membership. Known
explicit company actions are handled; unresolved actions, missing observations and
unverified identities are excluded from completed research curves. Read the app's
rules and exclusions before using the results. No trading orders are placed.
