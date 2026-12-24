---
name: music
description: >
  Open a menu to queue terminal background songs after the one
  that is playing, or preview a Grok startup chime. Use when the
  user runs /music, or asks to pick the next songs.
user-invocable: true
argument-hint: "[song name|clear]"
when-to-use: >
  Use when the user runs /music. With no song name, show the menu.
  A song name queues that song. clear cancels the queue.
---

# Music

The song that is playing finishes. Queued songs play in order, once each. Then the usual shuffle returns. Startup Chimes are Grok-open stings, not playlist songs.

1. If the user named songs after `/music`, run `/usr/local/bin/ai-tab-music music set` with each title as its own argument. `clear` runs that command with `clear`.
2. If they did not name a song, run `/usr/local/bin/ai-tab-music music` and read the `songs:` line. Also run `/usr/local/bin/ai-tab-music ready` and read the `ready:` line.
3. Call `ask_user_question` with four questions. Every song on the `songs:` line is an option, in that order.
   - "Which song plays next?" Put "Leave the shuffle", then **Startup Chimes** last.
   - "What plays after that?" Put "That's the list" first.
   - "And after that?" Put "That's the list" first.
   - "And after that last?" Put "That's the list" first.
4. Extra option ids: `leave-shuffle`, `startup-chimes`, `thats-the-list`. Song option ids are hyphenated slugs.
5. "Leave the shuffle" runs `music clear`. Otherwise stop at the first "That's the list" and queue the chosen titles, in question order, with `music set` and one argument per title. If the first answer is Startup Chimes, do not treat it as a playlist song; start the queue from the later answers.
6. If the first answer is Startup Chimes, call `ask_user_question` once more: "Which startup chime?" Options are every name on the `ready:` line, in that order, plus **Skip** last (`skip-chime`). Skip does nothing. Any other pick runs `/usr/local/bin/ai-tab-music ready` with that chime name (January, New Year, and so on). That overlays `afplay` of the tracks copy. Do not `music set` a Ready file. Do not stop the bed.
7. Reply with what the command printed.
