# Setup (free)
1. Join developer.ebay.com and create a Production keyset. eBay may require you to complete or opt out of "account deletion notifications" first, and may require approval for production use of the Browse API.
2. Create a public GitHub repository.
3. In Settings > Secrets and variables > Actions, add secrets EBAY_ID (App ID) and EBAY_SECRET (Cert ID). Under Variables, add SEARCH_URL with your eBay search link.
4. In Settings > Pages, set Source to "GitHub Actions".
5. Upload all these files, keeping the .github/workflows/hourly.yml path.
6. Open the Actions tab and run "Hourly deal search". Your site is at https://YOURNAME.github.io/REPONAME/

"Refresh results" reloads the latest search. "Run a new eBay search" opens GitHub, where you press "Run workflow", wait about a minute or two, then refresh.
If the hourly runs stop after a long quiet spell, re-enable the workflow in the Actions tab.
Never put your eBay keys in any of the files.
