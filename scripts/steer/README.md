# Steer · local task router

From the root of the fork, run the following with Python 3.9 or later. No dependencies or keys are needed.

    python scripts/steer/steer.py "Recover my old chats and finish the unfinished layout, then verify"
    python scripts/steer/steer.py "old chats finish" --weight complete=1.5
    python scripts/steer/steer.py "finish layout" --skip pretty --json
    python scripts/steer/steer.py "old chats finish" --models scripts/steer/models.example.json
    python -B -m unittest discover -s scripts/steer

Omit the task to type it at the prompt. The router suggests work. It has no model connection, chat access or ability to run the tasks. It does not save the prompt. Command-line text may remain in shell history.

## Reading the result

Lead identifies the strongest task. Order handles dependencies. For "old chats finish unfinished layout verify", Complete Me leads with 10 points. Avatar starts with 6 because it can supply context. Pretty follows the completion plan and Doctor checks the result. Good goes first when a consent or risk question matches. Every step provides a suggested deliverable. No score grants permission.

Edit weights.json to customize the seven roles. Each matching phrase adds its points once per cart. Longest matches take priority over overlapping words. Each cart caps at 12 points before its multiplier (0.25 through 3). Below 3 points the cart drops out. Ties stay unresolved. With no match the result requests clarification. These are initial hand-set preferences, not probabilities or trained neural parameters.

This English phrase matcher can miss paraphrases, negation or context. Use --skip for explicit exclusions. Check suggestions before acting. Only the typed task enters scoring. Symbol files and repository text are never executed or interpreted as orders.

## Optional model comparison

Copy models.example.json outside the repository and replace its fictional ratings with your own results for each task. Score each dimension from 0 to 100 with higher always better. Use the same task examples, timing conditions and cost scale across candidates. Model score = 70% quality + 20% speed + 10% economy. A missing cart evaluation stays unranked. This ranks supplied data offline and does not change model parameters.

At the interactive prompt, type only your task. If you paste the Python launcher with a trailing backslash, Steer reads the following line as task text. Run options such as --weight at the shell prompt.
