# Mobile usage

## Android (Chrome)

1. Open your public HTTPS URL  
2. Sign in  
3. Chrome menu → **Add to Home Screen** / Install app  
4. Use the bottom compose field for fast typing  
5. Use **y** / **n** patterns your Grok CLI expects for tool approval  

## iOS

Safari PWA support differs; HTTPS is required. Test cookies with `Secure` + correct `PUBLIC_ORIGIN`. Some users prefer a lightweight browser or SSH app for iOS.

## Tips

- Keep `SESSION_MAX_AGE` long enough for daily phone use (e.g. 7 days) if the host is personal  
- If the terminal is blank, check ttyd logs and that `grok` starts inside tmux (`tmux attach -t grok` over SSH)
