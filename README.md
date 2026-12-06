# AssetFeed for Sublime Text

Checks the selected text or the current file with the AssetFeed AI Detector and shows the AI-written share, the verdict and the flagged paragraphs in an output panel.

Requires Sublime Text 4.

## Use

1. Create an API key at [assetfeed.com/api-keys](https://assetfeed.com/api-keys?utm_source=sublime-assetfeed&utm_medium=readme).
2. Run **Preferences: AssetFeed Settings** from the command palette and set `api_key`. Instead of the setting, you can set the `ASSETFEED_API_KEY` environment variable before starting Sublime Text.
3. Open the command palette and run **AssetFeed: Check AI Text**. With a selection, the first selected region is checked. Without one, the whole file is checked.
4. The output panel shows the AI-written share, the verdict and the lines of each paragraph the detector flagged as AI-written or unsure.

The detector reads English text only and needs at least 50 words. The result is a probabilistic estimate, not proof. Paragraphs are the blocks of text separated by blank lines.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `api_key` | `""` | Your AssetFeed API key. When empty, `ASSETFEED_API_KEY` is used. |
| `timeout` | `60` | Seconds to wait for the response. |

## Network use and privacy

- The text you check is sent to `https://api.assetfeed.com/api/v1/ai-detector/checks`. Nothing is sent until you run the command.
- An AssetFeed API key is required. It is sent as a bearer token with each check.
- Checks made with an API key are not stored and are not used for training, see the [inference data policy](https://assetfeed.com/inference-data-policy?utm_source=sublime-assetfeed&utm_medium=readme).
- Each check uses AssetFeed credits. A text that can't be scored, such as one that is too short or not in English, is not charged. Free accounts get 100 credits a month. Pricing: [assetfeed.com/pricing](https://assetfeed.com/pricing?utm_source=sublime-assetfeed&utm_medium=readme).
- To try the detector without a key, use the free check in the browser: [assetfeed.com/ai-content-detector](https://assetfeed.com/ai-content-detector?utm_source=sublime-assetfeed&utm_medium=readme).
- API details: [assetfeed.com/ai-content-detector/api](https://assetfeed.com/ai-content-detector/api?utm_source=sublime-assetfeed&utm_medium=readme). Privacy policy: [assetfeed.com/privacy-policy](https://assetfeed.com/privacy-policy?utm_source=sublime-assetfeed&utm_medium=readme).

## Develop

`python3 -m unittest discover -s tests` runs the tests with a mocked HTTP layer.

## License

MIT. Made by [AssetFeed](https://assetfeed.com?utm_source=sublime-assetfeed&utm_medium=readme).
