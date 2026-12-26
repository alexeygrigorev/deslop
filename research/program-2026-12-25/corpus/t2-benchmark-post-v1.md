I benchmarked three local models on our own tasks and replaced the one we use every day.

Two DGX Sparks, all three models at 262K context. The benchmark is ours: 51 cases in 6 categories.

- Coding on our repos
- Drafting in my voice
- Ops questions over our docs
- Data tasks
- Summarization
- Agent tasks in a mock environment

Mock data only, no production data.

Quality, two runs each:
- Muse Glimmer 1.5: 94.5% and 94.5% (49 of 51 cases)
- GLM-5.3-Flash: 86.0% and 90.3% (45 and 47 of 51)
- DeepSeek V4.1 Flash: 42 and 43 of 51

On decode speed the order is the reverse.

Tokens per second, on short, medium and long prompts:
- DeepSeek V4.1 Flash: 73.5 / 103.2 / 72.9
- Muse Glimmer 1.5: 54.8 / 80.0 / 31.2
- GLM-5.3-Flash: 32.9 / 46.0 / 31.9

GLM also answers first: its first visible word comes in 0.1 to 0.2 seconds. Glimmer reasons before answering, so its first word takes 1.5 to 4.6 seconds.

The models differ by two to four cases out of 51, and GLM's own two runs differ by two cases. So the quality ranking is suggestive, not firm.

We still switched. Glimmer is now our standing local model. We deleted DeepSeek's cache, about 200 GB, and kept GLM as the alternative we can start when we need it.
