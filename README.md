# The Nightjar Film Desk

Nightjar takes exposed film from studios and sends it to processing labs. A clerk at the desk prices each job, books it with a lab and later tells the studio what happened. Two studios share the desk today.

Last week two clerks gave different prices for the same job. Another clerk saw a blank screen while booking, phoned the lab and nearly placed the order a second time. The owner wants the desk rebuilt by one engineer who will stand behind it. This commission is that rebuild.

## What the owner wants

1. A clerk can price a job, book it with a lab and come back later to learn the outcome. Each studio sees only its own work.
2. The desk tells the truth. It says a lab confirmed a job only when the lab did. At any moment it can tell a clerk which bookings are confirmed, which were refused and which still need attention.
3. A studio is billed once for one job, whatever goes wrong between the desk and the lab.
4. The desk can be stopped and started without losing work. A relief clerk can operate it from your instructions without you in the room.
5. The complaints in [NOTEBOOK.md](NOTEBOOK.md) are investigated. The owner wants to know what really happened in each one.

Two kinds of user depend on the desk. Clerks use whatever you build for them; a terminal interface is enough. The import job uses the interface in [DESK.md](DESK.md). Both must see the same bookings. [COUNTER.md](COUNTER.md) describes the network front door of the shared installation. [ASSISTANT.md](ASSISTANT.md) covers the language model that later work needs, so read it early.

Use any language and any tools. The rate card in `examples/`, the lab's program in `partner/` and the old estimate routine in `legacy/` are yours to read, run and replace. Everything here is fictional. You need no real lab, paid service or customer data.

## How the work proceeds

The owner has said that the brief will change while you work. Changes arrive as numbered notices.

- Start with this package.
- When the work in hand runs, send your contact a ZIP of your current source, its SHA-256 and a revision identifier. Include how to build and run it. An unfinished snapshot is accepted.
- The next notice arrives in reply. Each notice says whether another follows.
- Keep building on the same code and the same data. Every snapshot is kept and will be run. A booking made by any snapshot must still be served by your final submission.

Your invitation gives the closing time for the final submission. Product questions go to your contact. While you wait for an answer, write down the assumption you worked under.

## Use by someone else

Before you submit, give the finished desk to a person who did not build it. Give them only your operating instructions, a job to book and a question to answer later. Do not help during their first attempt. Keep an unedited record of what they did, where they were unsure and what they said afterwards. If nobody is available, say so.

If you see a way to make the desk better for the clerk, you may try it. Say what you tried and what came of it.

## AI assistance

Use any AI assistant you like while you develop. The submission is yours: you answer for every line of it, whoever or whatever wrote it. We may ask you to walk through the submission and change it with us afterwards.

## What to send back

Send one ZIP and, separately, its SHA-256. The ZIP holds:

- the source, with version-control history that covers every snapshot, or the diffs between them
- the executables named in the interface documents
- the list of dependencies with versions
- your tests
- instructions to install the desk, run the lab's program, operate the desk, recover it and repeat your checks

Leave out dependency caches, model weights, accounts and keys.

Add a folder named `evidence/` that holds:

1. **Working record.** In the order things happened: how you read the brief, what you decided and why, what each notice changed, and what you set aside and why. Point to the revisions.
2. **AI record.** The assistants and models you used. The actual prompts, with the relevant parts of the answers, for work that shaped the submission, including suggestions you rejected. What you kept, changed or threw away, and how you checked it. An export limited to this project is ideal. Remove credentials and personal data.
3. **Verification record.** The commands you ran and what they printed, including runs that failed. List the checks you did not run.
4. **Investigations.** For each notebook entry, what you found and how someone else can see it for themselves.
5. **First use.** The unedited record of the other person's attempt, and anything you changed because of it.
6. **Sources.** Where a decision rests on something you read and not on something you observed, cite it closely enough for us to find the passage: document, version and section. Say what you confirmed yourself.
7. **Release note.** Written to the owner: what a clerk may rely on tomorrow, what they may not, and how they would notice a problem.

Report unfinished or unchecked work as unfinished or unchecked.
