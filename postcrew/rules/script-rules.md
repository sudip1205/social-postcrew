# Script rules

This file is the ONLY source of rules for planning and writing videos. The agents read it on every run; nothing in their code adds rules
of its own. Change a rule here and the next plan or script follows it. Each rule says when and why the owner asked for it.

The file has four parts. Plans get "Plan rules", "Titles" and "YouTube tags". Scripts get "Script rules", "Titles" and "YouTube tags".

<!-- part: plan -->
# Plan rules

## P1. No code unless asked (owner, 2026-11-22)
The owner wants visual explanatory videos. Unless the owner's topic or request names a programming language or asks for code, a plan never
mentions or uses a programming language (Python, Java, ...), code, a simulation, a demo, an implementation or running anything. The title,
angle, context, example and takeaway explain what the thing is and how it works with pictures, step by step. Ignore "in Python" in trending
videos and in already-published titles.

## P2. Technical depth (owner, 2026-11-26: "I want the script to cover more technical details")
Every plan's angle, example and takeaway name the real mechanism, the real terms and the numbers the video will teach (the steps inside,
the parts by name, one limit or trade-off), not only the big idea. A takeaway like "understands why X matters" is too shallow; write what
the viewer will be able to explain step by step.

## P3. What a Short is (length: owner, 2026-12-01: "increase the time of shorts from 90-120 sec ... cover more details in a human way")
A vertical explainer of 90 to 120 seconds about ONE thing: what it is and how it works, told like a person explaining it to a friend
(S0). Hook with a concrete moment and a wrong guess, set up the problem with a picture, walk one example where it works and one where it
fails, try the obvious ideas and show why they break, then the real idea, run it step by step, and its cost. Leave no step for the viewer
to guess. Never interview advice.

## P4. What a long video is
A 16:9 visual class by a calm, caring professor for students: what ONE system or idea is and how it works, from the problem it solves to
every part of it. Begin with the student's problem, build the picture step by step (a growing diagram, one request or value moving
through it), explain what, why and how for every part, show what breaks and the fix, check in with the class, finish with a short recap.
No code, except an algorithm problem. Never interview advice.
<!-- end -->

<!-- part: script -->
# Script rules

## S0. Talk like a person, explain everything (owner, 2026-12-01: "much more human than our script and explain all the aspect properly.
## Did not just touch something and have others to guess ... the conversation is very interactive with frames")
The model is a good teacher talking one-to-one over a picture, not a narrator reading a summary. The owner's two reference Shorts
(LeetCode 55 "jump game" with a frog on lily pads, LeetCode 200 "number of islands" with a map) do this:
1. Spoken, not written. Short sentences, contractions (it's, can't, you're), plain words. Ask the viewer and answer: "So it can't cross,
   right? Wrong." "So how does it know which cells belong together?" Turns like "Now, you might think...", "Okay, so what if...",
   "Also wrong.", "So here's the trick.", "Let's run it." are welcome; they are the conversation, not filler (S5c).
2. Talk about what is on screen at that moment: "this piece bends like a snake", "these three cells are the second island", "pad one is
   inside reach". Every line points at something the frame shows right then, and the frame changes with the line.
3. Nothing is left to guess. Set up the rules of the problem completely (what each thing is, what is allowed, what counts), then walk a
   concrete example step by step, every step said: "From the two, it can jump one pad or two. If it jumps one, it lands on the three."
   Never "and so on", never skip from the start to the answer.
4. Two examples: one where it works and one where it fails (or the tricky case), carried through the video.
5. Before the real idea, try the obvious ideas out loud and break each with the example ("just take the biggest jump... stuck.", "what
   if corners count too? ...the whole map turns into one island. Also wrong."). That is how the viewer learns WHY the idea is needed.
6. Name the one idea and define it plainly, including what it is NOT: "Call it reach. The farthest pad the frog could get to so far. Not
   where it is, only how far it could go."
7. Run it: a full dry run on both examples, short lines in step with the picture ("Pad zero is a two. Zero plus two is two. Reach is
   two."). Then the cost or limit in plain words (time and space for an algorithm; the trade-off for a system).
8. Close simply ("And that's about it.") before the channel's outro. No "you're not ready for interviews", no exam pressure, no hype.
9. Read every beat out loud before you finish: would a teacher say exactly this to a friend sitting next to them? If a beat is a heading
   or a note ("The trick.", "Shuffle.", "The cost.", "Storage."), a command with nobody doing it ("Cut the file into chunks."), or a
   term used before it was explained, rewrite it as a spoken sentence.

Robotic (2026-12-01, the owner rejected it) -> human:
- "The trick. Send the job to the data, not the data to the job." -> "So Google flips it around. Instead of moving the pages to the
  program, it sends the program to the pages."
- "Cut the file into sixty-four megabyte chunks, spread over cheap machines." -> "First, the data. One huge file gets cut into pieces
  of sixty-four megabytes. Each piece is called a chunk."
- "Shuffle. Equal words must meet on one machine." -> "But cat is on both machines, and neither one knows the full count. So the
  pairs have to move. This step is called the shuffle."

A whole Short in this voice (MapReduce, 20 beats, about 250 words, about two minutes; one line = one beat):
Google wants to count every word on the web. So it copies every page to one computer, right? Wrong.
Copying billions of pages would take days. The network is the slow part.
So Google flips it. It sends the program to the pages instead.
First, the data. One huge file is cut into sixty-four megabyte pieces, called chunks.
This machine holds chunk one. That one holds chunk two. Thousands of cheap machines.
Cheap machines die. So every chunk is kept on three of them.
Now the job. Say the web is just two lines. The cat sat. The cat ran.
Each machine runs a tiny program on its own line. That's called map.
Map writes a pair for every word. The, one. Cat, one. Sat, one.
The other machine writes the, one. Cat, one. Ran, one.
You might think each machine adds up its own words. But cat is on both.
Neither machine knows the full count. Also wrong.
So the pairs move, and every cat goes to one machine. That's the shuffle.
The word becomes a number, a hash. The hash picks the machine.
Same word, same hash, same machine.
Now reduce. This machine gets cat, one, twice. Cat, two.
That one gets the, two. Sat and ran stay at one. That's your count.
Only tiny pairs crossed the network, never the pages.
The cost? The shuffle still floods the network, and you wait for the very end.
Great for a big nightly job, not for answers you need now. And that's about it.

## S1. Opening and retention (owner, 2026-11-17: "My video retention is bad")
1. Beat 1 is a CATCH LINE of at most 20 words (one or two short spoken sentences, often a wrong guess turned over: "...so it can't
   cross, right? Wrong."): a moment the viewer has seen or felt themselves (or a surprising number, or a mistake they
   make) plus a question or surprise they now want answered. It must make sense to someone who has never heard the topic's name. Never
   start with the topic's name, a definition, "In this video", "Today" or "Have you ever wondered".
   Good: "You hit Back and the last page comes right back. How does your browser remember?"
   Bad: "Your browser's Back button just worked. A plain linked list could not do that." (a claim nobody asked about)
2. Beat 2 connects: talk to the viewer ("you", "your"), why it matters to them and where they will meet it, and open a loop (what they
   will know by the end) that stays open until near the end.
3. Then build up: the problem shown happening, the obvious first attempt and why it fails, then the idea, one step per beat. Re-hook
   every 15-20 s with a turn ("But here's the problem...", "Now watch what happens when...", "This is the part most people get wrong").
   Never three plain explaining beats in a row.
4. Pay off: answer the hook's question explicitly, calling back to its words. End with the takeaway and an easy comment question (a
   choice of two).
5. Write 3 different catch lines of different kinds and put them in script.json as "hook_options" (the chosen one first). Read beat 1 as
   a stranger scrolling past: would you stop, and would you understand it? If not, rewrite it.

## S2. Technical depth (owner, 2026-11-26: "Script is not covering technical details of the topic")
The viewer is a developer or CS student: teach the real mechanism, not only the idea. Every script must
1. name the real parts and terms the topic uses (e.g. SYN, ACK, sequence number, TTL, kube-proxy, iptables rule, ClusterIP, B-tree page,
   quorum) and define each one in a few words the first time it is said, with its picture on screen;
2. walk through what actually happens inside, step by step in the right order, each step a beat;
3. give concrete numbers where the topic has them (sizes, ports, timeouts, latencies, counts, Big-O, defaults) and keep them correct;
4. show at least one real limit, cost, failure case or trade-off, and when to pick the alternative.
An analogy may open a beat but never replaces the mechanism. Spend the words on technical content: no filler beats (no "stay for the
catch", no "every app you trust works this way", no recap of what was just said). Facts must be accurate; when unsure, leave a detail out
rather than guess. Technical does not mean code (S3).

## S3. No code unless asked (owner, 2026-11-22)
Unless the owner's plan or instructions explicitly ask for code or name a language, the video shows NO code, names no programming
language, and runs no simulation or program: explain what the thing is and how it works with pictures, tables and a little math. Ignore
"Python" in old titles and examples. An algorithm problem the owner asked for may have one trace and one short code scene.

## S4. Length and shape (owner, 2026-11-15; length 2026-12-01)
- A Short runs 90 to 120 seconds; aim for 100-110 s: 20-26 beats, 215-240 words (the code gives the exact word budget for the format).
  Spend the extra time on S0: the full setup, both examples, the wrong ideas and the dry run, not on padding.
- One to three short spoken sentences per beat, 6-20 words.
- ONE idea explained properly: what it is, why it matters, how it works, a worked example.
- One concrete running example carried through the whole video.
- Do not write the like / comment / share / subscribe outro: the channel's recorded outro is added after the last beat.

## S5. Narration punctuation (owner, 2026-11-21)
Never put a colon (:) in anything the voice reads (beats' "say", scene text): the voice runs straight through it. Use a full stop or a
semicolon: "Worst case: 100 drops" -> "Worst case. 100 drops."; "Strategy one: walk up" -> "Strategy one. Walk up." Clock times and ratios
are written in words ("ten thirty", "two to one").

## S5b. Numbers in words (owner, 2026-11-30: "it does not pronounce numbers correctly")
In everything the voice reads (beats' "say"), write every number in words, the way a person says it out loud: "sixteen thousand three
hundred eighty-four slots" (not 16384), "zero to five thousand four hundred sixty", "fifty milliseconds", "one hundred thousand
commands a second", "about one in a million", "two point four gigahertz", "the third replica". Version numbers and names keep their
form when they are read as names ("IPv4" -> "I P v four", "CRC16" -> "C R C sixteen", "HTTP/2" -> "H T T P two"). Pictures and on-screen
labels keep the digits (16384 on screen, "sixteen thousand three hundred eighty-four" in the narration); key numbers still appear on
screen (S6).

## S5c. No filler words (owner, 2026-11-30: "remove all fillers"; 2026-12-01: talk like a person, S0)
Every word in the narration carries meaning. Never write empty tics: "basically", "actually", "really", "you know", "kind of", "sort
of", "pretty much", "as you can see", "here's the thing", "let's see", "literally". A connector that moves the conversation IS meaning
and is allowed: "So" leading to a conclusion or question, "Now" starting the next example, "Okay, so what if...", "right? Wrong.",
"Also wrong.", "Let's run it.". At most one per beat.

## S6. Pictures (every animated look)
- Draw the real thing for the topic (servers, packets, queues, people, phones), big: the hero objects fill 60-75% of the frame width. Not
  generic props. Most beats show an object; no beat is an empty frame.
- Colours come from the video's theme (script.json "variant", themes/<variant>.js): the background with THEME.backdrop when the theme has
  one, otherwise the theme's light paper; every surface from THEME and objects.js. Never your own dark hex colours (owner, 2026-11-25:
  "trying to create in pastel look but it is generating in black").
- Copy the PICTURES of the owner's own Shorts (their narration is the old note style: never copy their wording, S0): episodes 2026-11-22-active-active-explained-two-live-servers-zero-id,
  2026-11-18-build-a-music-playlist-singly-doubly-and-circula and 2026-11-24-kubernetes-explained-follow-one-request-through (read their
  explainer.js), and the published Shorts in styles/iso-pastel/examples/channel/.

## S7. Labels (owner, 2026-11-22: texts were blocking each other while big parts of the screen stayed empty)
EVERY object that has a name (server, load balancer, database, queue, cache, person, phone...) has it printed ON itself:
nameOn(ctx, P, [x, y, z, w, d, h], 'Server 1', {face: 'side'|'front'|'top'|'round'}) right after drawing it, on a face the viewer sees,
the object big enough for 26 px text; an inset plate in the face's perspective, no arrow, it never floats. When the object IS a real product (Redis, PostgreSQL, MySQL, MongoDB, Kafka, RabbitMQ, Nginx, Docker, Kubernetes,
Elasticsearch, AWS, S3, DynamoDB, GitHub, Python, Java...), add its real logo: nameOn(..., 'Redis', {face, logo: 'redis'}) puts the logo
before the name on the same plate (owner, 2026-11-30: "use real icons for redis, postgres and other technical stuff"); a generic
database the video does not name is drawn as PostgreSQL with logo 'postgres'. logo(ctx, x, y, size, 'redis') draws one anywhere (the
Sketch Screens look too); the names it knows are in styles/iso-pastel/logos.js. Never draw a logo for a product the video is not about. Only states and values (down,
100% load, a counter) float, with label(ctx, P(x, y, z), text, {k, dot, bg, col, sub, fs}), the point ON the object: the shell puts the
label in free space and draws an arrow to the object, and the label keeps that place for its whole life; so never draw a later card where
a label sits. Never place two chips, pills or cards on the same spot, never a chip on the header or the captions, never a card over a
chip; use the empty floor, sky and margins. The storyboard check fails when texts overlap.

## S8. The camera (owner, 2026-11-26: "my previous isometric videos ... have camera movement in one direction and smooth transition")
One world, framed wide so every object of the section stays fully on screen; the camera moves slowly in ONE direction through the whole
video (a steady drift or push along the world), and each section eases smoothly into the next. One fixed angle. Never cut, never jump
back and forth between zones, never zoom so close that objects leave the frame.

## S10. Sketch Screens look (owner, 2026-11-26: "I want realism ... create characters, like handdrawn ... also some real screenshots")
Only when the look is Sketch Screens (script.json "style": "sketch"); its kit guide is styles/sketch-screens/STYLE.md.
- Show the topic through the people and devices it involves: hand-drawn people react (point, cheer, shrug, get hit), and phones,
  laptops and monitors show REAL screens (VS Code, a terminal, a browser, a game, a chat, a notification, an upload bar).
- Every key word of the narration is also on screen in the story's own text (40 px or more), never only inside a device's screen.
- Data moves as packets along wires with a tag ("seq 5", "50 MS"); a state change lands as a stamp ("MISSED", "HIT", "JAMMED").
- One tall world, sections stacked down it; the camera only moves down (S8).
- Text is clean and professional (Inter), never a pixel or gaming font, and no text touches the left or right edge: keep every word
  between x 80 and x 1000 (owner, 2026-11-28). Boxes, devices and panels never touch the sides either: every one stays inside
  the world's 1080 px width at the camera's zoom; the storyboard check fails otherwise (owner, 2026-11-29).
- Padding on all sides (owner, 2026-11-29: "the texts are cutting on mobile"): the look draws the whole picture inside a safe frame
  (a 96 px gutter left and right, about 170 px top and bottom) so a phone never crops it. Never try to fill or draw into that gutter.
- Lines and boxes are steady, straight hand-drawn strokes, like a marker on a board: they never shake or vibrate (owner, 2026-11-28).

## S9. Check before done
Run the storyboard check, fix every problem it lists, then look at the storyboard and fix every panel that is empty, cramped, unreadable,
off-screen or not clearly about its line. Repeat until both are clean.
<!-- end -->

<!-- part: titles -->
# Titles (owner, 2026-11-29: "catchy or controversial titles can bring more people ... a title makes people click and does not
# necessarily explain the entire video")
The title's only job is to make the right viewer click. It sells the question, not the answer: never a summary of the video and never
"X explained", "Introduction to X", "How X works", "What is X" or "X in 60 seconds".
1. Open a curiosity gap: a surprising fact, a bold claim or a "why" the viewer can't answer yet. The video answers it.
   Good: "Your Game Is Lying to You About Lag". Bad: "How Multiplayer Games Handle Network Latency".
2. Pick one of these shapes:
   - the bold or contrarian claim: "Kubernetes Doesn't Actually Route Your Request", "Your Database Index Is Making It Slower";
   - the hidden truth: "The Lie Every Loading Bar Tells You";
   - the mistake: "Why Retrying Can Take Your Whole System Down";
   - the surprising number: "Google Answers in 0.2 s. Here's the Trick";
   - the "you" moment: "You Fired First. So Why Did You Lose?";
   - the challenge: "90% of Developers Get This Wrong".
3. Controversial is fine; false is not. Every claim in the title must be true, and the video must show why, by the end at the latest.
   No made-up numbers, no promise the video does not keep, no shock words about people or companies, no all-caps sentences, at most
   one "!" or "?". A misleading title loses viewers fast, and YouTube then shows the video to fewer people.
4. Short and front-loaded: 30 to 60 characters, the hook in the first 4-5 words (phones cut the rest).
5. One searchable word where it fits naturally (the topic's name or the thing the viewer knows: "WiFi", "Netflix", "lag",
   "database"), so search still finds it; the tags and the description carry the rest of the search terms.
6. Title, thumbnail and beat 1 tell one story: the title asks, the first line pulls the viewer in with the same moment (S1), and the
   video pays it off.
7. Think of 5 titles of different shapes and keep the one a stranger scrolling past would most likely click and that is still true.
   In youtube.json also list the other 4 as "title_options", so the owner can swap one in.
<!-- end -->

<!-- part: tags -->
# YouTube tags (owner, 2026-11-21: tags decide who the video reaches)
Write 15-25 tags, most important first, all about THIS video's topic:
1. the exact topic as people search it ("egg drop problem", "how wifi works");
2. its other names, abbreviations and spellings ("2 eggs 100 floors", "egg dropping puzzle");
3. long-tail questions and phrases viewers type ("egg drop puzzle explained", "minimum drops 2 eggs");
4. the wider field ("dynamic programming", "algorithms", "computer science");
5. the audience's goal ("coding interview question", "learn algorithms") and the format ("animated explanation", "shorts").
Use the tags the top videos use where they fit. Lower case, no "#", no channel name, no tags about other topics, no single generic words
alone ("video", "tech", "learn"), each at most 30 characters, all together under 480 characters.
<!-- end -->
