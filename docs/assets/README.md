# Welcome card assets

Upload the background and font for each server from the welcome-card dashboard.
Miki stores them in `data/welcome_assets/<guild_id>/background.png` and
`data/welcome_assets/<guild_id>/font.ttf` so they survive restarts and do not get
shared between servers.

Without custom assets, the card uses the configured background color and Pillow's
default font. Backgrounds are center-cropped to 800 × 300 pixels.
