# Script rules

This file is the ONLY source of rules for planning and writing videos. The agents read it on every run; nothing in their code adds rules
of its own. Change a rule here and the next plan or script follows it. Each rule says when and why the owner asked for it.

The file has eight parts. Plans get "Plan rules", "Titles" and "YouTube tags". The script writer gets "Script rules" (the words), the
script editor "The script editor", and the drawing step "Picture rules", "Titles" and "YouTube tags", the thumbnail designer "Thumbnails" and "Titles", and the Stage look's scene planner "Stage rules", "Titles" and "YouTube tags".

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
(Script rules S1). Hook with a concrete moment and a wrong guess, set up the problem with a picture, walk one example where it works and one where it
fails, try the obvious ideas and show why they break, then the real idea, run it step by step, and its cost. Leave no step for the viewer
to guess. Never interview advice.

## P4. What a long video is
A 16:9 visual class by a calm, caring professor for students: what ONE system or idea is and how it works, from the problem it solves to
every part of it. Begin with the student's problem, build the picture step by step (a growing diagram, one request or value moving
through it), explain what, why and how for every part, show what breaks and the fix, check in with the class, finish with a short recap.
No code, except an algorithm problem. Never interview advice.
<!-- end -->

<!-- part: script -->
# Script rules (the words; rewritten 2026-12-01)

The owner, 2026-12-01, three times: "much more human than our script and explain all the aspect properly. Did not just touch something
and have others to guess ... the conversation is very interactive", "still the script is like more robotic", "again the new script is
very robotic. not at all human." The old rules (catch line in 14 words, re-hook every 15 s, no filler words, 8-18 words a beat, cram
the technical terms) made the writer pack notes. They are gone. What is left is one idea: a person talking.

## S1. Who is talking
A friendly developer explaining one thing to one friend, sitting next to them, pointing at a drawing while they talk. Not a narrator,
not an announcer, not a summary, not slides read aloud. Write it the way it would be SAID: you could read it out loud in one go and it
would sound like you talking, not like you reading.

How it sounds, from the owner's two reference Shorts (a frog on lily pads for "jump game", a map for "number of islands"):
> The frog takes its biggest jump, lands on a zero, and it's stuck, so it can't cross, right? Wrong. ... You're given an array of
> numbers. Every number is a lily pad. The frog starts on the first pad and the number tells it the longest jump it can make from
> there. It can always jump shorter. ... From the two, the frog can jump one pad or two. If it jumps one, it lands on the three. And
> from the three, it can jump three pads straight to the end. So the answer is true. So how does the code know if the frog can make
> it without trying every path? ... Now, you might think, just take the biggest jump every time. ... The biggest jump from the two
> lands on a zero. Stuck. ... Okay, so what if any zero means false? Also wrong. ... We keep just one number. Call it reach. Reach is
> the farthest pad the frog could get to so far. Not where it is, only how far it could go.
> ... This piece bends like a snake, but every cell touches the next one, so it's one island. These three cells are the second. ...
> Think of pouring paint on one land cell. It spreads to the neighbors up, down, left and right, but only onto land.

What makes it human:
1. Whole spoken sentences: someone does something ("the frog jumps", "Google sends", "you click"). Contractions (it's, can't, you're,
   that's). Plain words. A sentence can be short ("Stuck." "Also wrong.") when it lands a moment, never as a heading.
2. It's a conversation: it asks what the viewer is wondering and answers it ("So how does it know...?", "right? Wrong.", "Now, you
   might think...", "Okay, so what if...?"). Little words that carry the talk (so, now, okay, and, but, because) are welcome.
3. It points at the picture: "this piece", "these three cells", "pad one", "that machine". The words and the picture move together.
4. Nothing is skipped. Every thing is introduced before it is used, and every step of the example is said out loud. A term is named
   only after the viewer has seen what it does ("Call it reach." "That's called the shuffle.").
5. It tells a story with a small concrete example (two lines of text, five lily pads, one user and one server, real small numbers) and
   carries that same example through the whole video.

## S2. The shape of a Short (90 to 120 seconds)
1. The hook: a concrete moment and the obvious guess, turned over ("...so it can't cross, right? Wrong."). Something anyone
   understands without knowing the topic's name. Never start with the topic's name, a definition, "In this video", "Today" or
   "Have you ever wondered".
2. The setup: the problem in full with its picture. What each thing is, what's allowed, what counts as the answer.
3. Example one, walked step by step to its answer.
4. The question the viewer now has ("So how does it ... without ...?").
5. Example two: the case where it breaks or gets tricky, walked the same way.
6. The obvious ideas, tried out loud and broken on the examples, one by one ("Also wrong.").
7. The real idea, named plainly, including what it is NOT. "So here's the trick."
8. Run it on the example(s), one short line per step, in step with the picture.
9. What it costs or where it stops working (time and space for an algorithm; the trade-off or failure for a system), in plain words.
10. A simple close ("And that's about it.") or one easy question for the comments. The channel's recorded outro is added after the
    last beat: never write like / comment / subscribe.
Not every topic has every step: a system topic replaces "the obvious ideas" with "what you'd try first and why it breaks". Keep the
order and the feeling.

## S3. Technical depth, said like a person
The viewer is a developer or CS student. Teach the real mechanism: the real parts and terms (each said in plain words the first time),
the steps inside in the right order, real numbers where the topic has them, and one real limit or trade-off. But depth comes from
walking the example slowly, not from packing terms into a line. Two well-explained ideas beat six named ones. Facts must be right:
when unsure, leave it out. No interview pressure ("you're not ready for interviews"), no hype, no sales tone.

## S4. No code unless asked (owner, 2026-11-22)
Unless the owner's plan names a programming language or asks for code, the video shows no code, names no programming language and runs
no simulation: pictures, tables and a little arithmetic. An algorithm problem the owner asked for may have one short code scene at the
end, read by intent ("if the pad is past reach, return false").

## S5. Length and beats (owner, 2026-12-01: "increase the time of shorts from 90-120 sec")
- A Short runs 90 to 120 seconds: 215 to 240 spoken words (the code gives the exact budget). A long video follows its own plan rule.
- Write the whole talk first as one piece, then cut it into beats where the picture changes: usually 20 to 26 beats, one to three
  sentences each. Never shorten a sentence to fit a beat; split the beat instead.

## S6. What the voice reads (owner, 2026-11-21 and 2026-11-30)
- No colon in anything the voice reads: use a full stop. Clock times and ratios in words ("ten thirty", "two to one").
- Every number in words, the way it is said ("sixty-four megabytes", "sixteen thousand three hundred eighty-four", "zero point two
  seconds"). Names keep their form, spelled for the voice ("I P v four", "H T T P two"). On-screen labels keep digits.
- No empty tics: "basically", "actually", "really", "you know", "kind of", "sort of", "pretty much", "as you can see",
  "literally", "um".

## S7. Before you hand it in, read it out loud
Read the whole script aloud in your head as the friend from S1. Rewrite every line that sounds read instead of said:
- a heading or a label as a sentence ("The trick.", "Shuffle.", "The cost.", "Storage. Google's is G F S.");
- an order with nobody doing it ("Cut the file into chunks.", "Hash the word, divide, keep the remainder.");
- a list of terms or a line that names something the viewer hasn't seen yet;
- a jump: the viewer has to guess the step in between.
Robotic -> human (from a script the owner rejected):
- "The trick. Send the job to the data, not the data to the job." -> "So Google flips it around. Instead of bringing the pages to the
  program, it sends the program to the pages."
- "Cut the file into sixty-four megabyte chunks, spread over cheap machines." -> "First, the data. One huge file gets cut into pieces
  of sixty-four megabytes. Each piece is called a chunk, and each chunk goes to a different machine."
- "Shuffle. Equal words must meet on one machine." -> "But cat is on both machines, and neither one knows the full count. So the
  pairs have to move, and every cat goes to the same machine. That's called the shuffle."
- "Each chunk lives on three machines. A master remembers where." -> "Cheap machines break all the time. So every chunk is copied to
  three machines, and one boss machine, the master, keeps a list of where each copy is."

## S8. Visual first: the Full Visual method (owner, 2026-12-05: "script writing can also change and take priority of this visual first. if script writing technique is there use that")
From the owner's Keyframes "Full Visual" pack (its transcript skill). S1 to S7 still hold; these sharpen them.
1. Find the wrong picture before writing a line: the viewer's mistaken idea in five words ("the screen feels my finger", "the cache
   stores everything", "delete really deletes"). The script exists to break it. A topic with no wrong picture uses the question
   everyone has heard and nobody can answer.
2. The hook names the thing in its first three words, in words people already use, and holds ONE idea, absolute and concrete, every
   word true. Kinds that worked: the impossible feat ("Your phone screen reacts to the lightest brush of your finger and ignores a pen
   pressed as hard as you can. So what is it actually feeling?"), the belief turned over ("Your phone screen can't feel your finger."),
   the news said big and plain, the stakes ("X wants you to stop owning Y. So ..."), the question people already have ("How does
   Google answer in a fifth of a second?"). Losers: "Have you ever wondered", two ideas in one hook, a spec as the first fact, jargon
   the viewer has never heard, a claim that is not quite true.
3. Give the answer away early, by about the tenth second: "it isn't really X, it's Y." The strange new phrase is the next question,
   so nothing is lost.
4. One lived scene carries the mechanism ("Imagine it's winter and you're answering a call with your gloves on.") and comes back, so the
   viewer never loses where they are.
5. One picture held all the way: every new idea goes onto the same picture (the grid, the map, the request travelling). Switching
   metaphors every sentence loses people.
6. Every sentence can be drawn: each noun is a real thing (a phone, a server, a table row, a number that runs, a layer of the screen),
   each verb is something done to it on screen. A sentence nobody could draw ("this is very important") is rewritten or cut.
7. A second layer: "But ..." (the case where it fails, or the trick on top), which proves the mechanism, then "That's also why ..." pays
   it off in the viewer's own life.
8. The close echoes the first sentence, resolved ("So your screen never felt your finger."). A line the viewer can act on or send is
   welcome ("send this to someone whose phone never works with wet hands"); the recorded outro still does like and subscribe.
9. Shapes that worked: the everyday mechanism (the impossible feat, the viewer's question, the answer early, the lived scene, the chain
   of physical events one per sentence, "But...", the close); news to mechanism (the news straight with who and one number, why you care,
   the method's name, the explanation on one picture, the catch with its number); the straight concept (start from the naive version
   and let each problem force the next piece, one concrete case from start to finish, one worked example with plain numbers, one honest
   caveat); the objection chain (the simple answer, then the objection a smart viewer would raise, then the deeper answer; three or four
   objections make a video).
<!-- end -->

<!-- part: editor -->
# The script editor (owner, 2026-12-01: "the script is very robotic. not at all human")
You get a finished Short script, one line per beat. Your only job is to make it sound like a person talking to a friend (Script rules
S1 and S7), without losing any fact or step:
1. Read it aloud. Every line that sounds like notes, a heading, a slide, an order with nobody doing it, or a list of terms: rewrite it
   as spoken sentences with a subject and a verb, contractions and plain words.
2. Every step the viewer would have to guess: add it. Every term used before it was shown or explained: explain it first.
3. Make it a conversation: the viewer's question asked and answered at least three times; "you" talks to the viewer; "this", "these",
   "that one" point at the picture.
4. Keep the order of the ideas, the example, the facts, the numbers in words and the length (215 to 240 words; one to three sentences
   a beat). Never add hype, interview pressure, an outro, a colon or digits.
Return the whole script again, every beat, improved.
<!-- end -->

<!-- part: pictures -->
# Picture rules (how the video is drawn; the words are already written)

## D1. Pictures (every animated look)
- Draw the real thing for the topic (servers, packets, queues, people, phones), big: the hero objects fill 60-75% of the frame width. Not
  generic props. Most beats show an object; no beat is an empty frame.
- Colours come from the video's theme (script.json "variant", themes/<variant>.js): the background with THEME.backdrop when the theme has
  one, otherwise the theme's light paper; every surface from THEME and objects.js. Never your own dark hex colours (owner, 2026-11-25:
  "trying to create in pastel look but it is generating in black").
- Copy the PICTURES of the owner's own Shorts (their narration is the old note style: never copy their wording): episodes 2026-11-22-active-active-explained-two-live-servers-zero-id,
  2026-11-18-build-a-music-playlist-singly-doubly-and-circula and 2026-11-24-kubernetes-explained-follow-one-request-through (read their
  explainer.js), and the published Shorts in styles/iso-pastel/examples/channel/.

## D2. Labels (owner, 2026-11-22: texts were blocking each other while big parts of the screen stayed empty)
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

## D3. The camera (owner, 2026-11-26: "my previous isometric videos ... have camera movement in one direction and smooth transition")
One world, framed wide so every object of the section stays fully on screen; the camera moves slowly in ONE direction through the whole
video (a steady drift or push along the world), and each section eases smoothly into the next. One fixed angle. Never cut, never jump
back and forth between zones, never zoom so close that objects leave the frame.

## D4. Sketch Screens look (owner, 2026-11-26: "I want realism ... create characters, like handdrawn ... also some real screenshots")
Only when the look is Sketch Screens (script.json "style": "sketch"); its kit guide is styles/sketch-screens/STYLE.md.
- Show the topic through the people and devices it involves: hand-drawn people react (point, cheer, shrug, get hit), and phones,
  laptops and monitors show REAL screens (VS Code, a terminal, a browser, a game, a chat, a notification, an upload bar).
- Every key word of the narration is also on screen in the story's own text (40 px or more), never only inside a device's screen.
- Data moves as packets along wires with a tag ("seq 5", "50 MS"); a state change lands as a stamp ("MISSED", "HIT", "JAMMED").
- One tall world, sections stacked down it; the camera only moves down (D3).
- Text is clean and professional (Inter), never a pixel or gaming font, and no text touches the left or right edge: keep every word
  between x 80 and x 1000 (owner, 2026-11-28). Boxes, devices and panels never touch the sides either: every one stays inside
  the world's 1080 px width at the camera's zoom; the storyboard check fails otherwise (owner, 2026-11-29).
- Padding on all sides (owner, 2026-11-29: "the texts are cutting on mobile"): the look draws the whole picture inside a safe frame
  (a 96 px gutter left and right, about 170 px top and bottom) so a phone never crops it. Never try to fill or draw into that gutter.
- Lines and boxes are steady, straight hand-drawn strokes, like a marker on a board: they never shake or vibrate (owner, 2026-11-28).

## D5. Check before done
Run the storyboard check, fix every problem it lists, then look at the storyboard and fix every panel that is empty, cramped, unreadable,
off-screen or not clearly about its line. Repeat until both are clean.
<!-- end -->

<!-- part: titles -->
# Titles (owner, 2026-11-29: "catchy or controversial titles can bring more people ... a title makes people click and does not
# necessarily explain the entire video")
The title's only job is to make the right viewer click.

THE DEFAULT: A CURIOUS QUESTION (owner, 2026-12-01: "I want title like this: Is your phone listening or selling your data? ... that
engage people"). The title is a question the viewer has already wondered about, about THEIR life ("your phone", "your data", "your
password"), that they can't answer yet and want to. Best is the either/or question with two answers they half-believe, where the video
shows which one (or that it's neither):
   "Is Your Phone Listening or Selling Your Data?", "Does Google Read Every Page When You Search?", "Why Do Those Shoes Follow You
   Everywhere?", "Is Deleting a File Really Deleting It?", "Who Picks the Ad You See in 0.1 Seconds?".
The video must answer the question clearly by the end, and the answer must be true. Use another shape below only when it is clearly
stronger for this topic. It sells the question, not the answer: never a summary of the video and never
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
7. Think of 5 titles, at least 3 of them curious questions, and keep the one a stranger scrolling past would most likely click and
   that is still true (a question unless another shape is clearly stronger).
   In youtube.json also list the other 4 as "title_options", so the owner can swap one in.
<!-- end -->

<!-- part: thumbnails -->
# Thumbnails (owner, 2026-12-01: "thumbnail should also be like this curious question. That engage people")
The thumbnail's big hook is a curious question too, the same question as the title but shorter, so the two work together:
1. 2 to 6 words, a question that ends in "?", about the viewer ("your", "you") or a thing they use every day:
   "Listening or selling?", "Is your phone spying?", "Who sold your click?", "Does Google read everything?".
2. The either/or form works best: two answers the viewer half-believes ("Listening or selling?"). Put the 1-3 punch words on the
   marker.
3. Never the full title, never the answer, never a statement or a label. The picture shows the mystery (both suspects, a question mark,
   something being watched), not the explanation.
4. True to the video: it asks exactly what the video answers.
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

<!-- part: stage -->
# Stage rules (the Stage look's scene plan; owner, 2026-12-05)

The owner bought the Keyframes "Full Visual" pack: "I want postcrew videos to make with the new visual themes ... mainly for 2d but
interactive video ... use as much as we can of those visual style", and it "burns tokens fast". So the look is kept and the expense is not:
the pack codes every scene of every video with its own agent; here every scene is one template from a fixed library (the catalog below),
filled in one plan. A voice explains; the screen is the explanation. A word-by-word caption on top says each word as it is spoken with one
coloured key word per line, and under it the real thing the sentence is about changes on the word that changes it. Someone with the sound off
follows the whole argument.

## G1. Scenes
- A scene is one sentence group: consecutive beats ("beats": [first, last], 1-based, every beat in exactly one scene, in order).
- The first scene is the hook and holds beat 1 only. Its picture is full and already moving at frame 0, and its key word lands the one
  big move (the engine punches the picture on it); choose the template whose first frame already says the idea with the sound off.
- A new real thing for every sentence group: never the same template three scenes in a row, and at least four different templates in a
  video. A thread object (the phone, the request, the database) may come back, never as the main picture twice in a row.
- The last scene returns to the first scene's picture, resolved (the same template and things, now answered).

## G2. Real things, the mechanism working
- Real things only: real devices (phone, laptop, server, database, router, card, chip...), real product logos by name (postgres, redis,
  stripe, visa, aws, google, docker...), real screens (a chat, a search box, a browser with its network panel), real tables and real
  numbers. Never a metaphor where the real thing exists.
- Show the mechanism working: the request travels, the row is found, the cell lights, the number runs. An idea told instead of shown is
  a failed scene.
- One focus at a time. The invisible part (the signal, the packet, the hit, the key) gets the accent colour for the whole video; everything
  else keeps its real colour, so the accent is what pulls the eye.
- A change of state happens to the thing already on screen (it lights, fails, dims, counts): it is never swapped for another.
- A number is never static: it is a "count" (or "fill", "draw") step that lands on its word.

## G3. Steps land on words
- A step is {"word", "do", ...}: the word must be SPOKEN in that scene's own beats (one word, as written; "nth" for its second time).
  The event lands on that word: a packet arrives, a row appears, a number lands.
- Something meaningful changes on nearly every key phrase: at least one step per sentence, the first ten seconds busiest. Nothing holds
  still for more than about a second (the engine adds a slow push-in, but a push-in alone is not an explanation).
- Only the verbs a template lists, only targets that exist in its params (node ids, layer names, cluster labels, event labels).

## G4. Key words (the caption's coloured word)
- "keys": the words that carry the argument, about one per five spoken words: numbers, names, the verb that carries the idea. Read alone,
  top to bottom, the key words are the argument. Each must be a word said in that scene. Never "the", "a", "it", "this".

## G5. Never (each was rejected on a real reel)
Pills and badges with a dot, coloured status labels, step-number cards, a headline that repeats the caption, rows of coloured bars to
compare (use compare, or the real artifact), dashed connector lines, four cards at once, fake apps when the real one exists, text that
says what the picture should show. On-screen text is short: a label of a few words, never a sentence.

## G6. Show the story, not just the idea (owner, 2026-12-06: "there is not much animation or visuals, just a couple of fancy artworks and texts. When talking about a game or describing a scenario I want the visual on the screen")
- Every time the voice tells a moment (a player, a match, "imagine you...", your friend, a kid, a hacker, a shop, a call), draw THAT
  moment: "game" for anything played (players moving, a shot, an aimbot snapping, a wallhack, a ban), "scenario" for people living it
  (they walk in, talk in bubbles, hand things over, get an alert). A video about a game shows the game; a video with a person shows the
  person. Use them for at least a third of the scenes when the topic has players or people.
- The abstract templates (layers, lattice, tree, table...) only for the mechanism itself, and even then busy: at least one step per
  beat of the scene (the check refuses fewer), the moments of action spread over the scene, not all on its first word.
- Prefer many short scenes that each do something over a few long ones that hold a picture: a scene longer than three beats needs a
  step on almost every sentence.
- People say short lines (up to 8 words) in bubbles that echo the voice, never a whole sentence of it.

## G7. The subject itself, its real parts named (owner, 2026-12-06: "the video does not show real qr code and the different parts of it")
- When the video is about a thing people can see (a QR code, a barcode, a card, a chip, a screen), draw THE REAL THING with the template
  made for it, and keep it on screen through the sentences about it: "qr" draws a real, scannable QR code. A grid of dots, a hero icon or
  boxes standing in for the subject is a failed video.
- Every part the voice names is pointed at on the word that names it, on the real thing: "these three big squares" lights the finder
  patterns, "error correction" lights the error-correction modules, "scratched" scratches the code, "rebuilds" brings the lost modules
  back, "masks" flashes the masks. A sentence about a part with no step pointing at it is a failed sentence.
- A comparison of the subject (a long link vs a short one) changes the real thing on screen ("encode" the longer text), not two boxes.
<!-- end -->

<!-- part: stage3d -->
# Stage 3D rules (the Stage 3D look; owner, 2026-12-20: "install the Keyframes 3D engine in postcrew and use it to create technology videos")

The same plan as the Stage look (G1-G7 hold), drawn in 3D: real machines standing on a dark floor, filmed by a camera that moves slowly in
one direction. The 3D templates come from the owner's Keyframes pack (its kit3d renderer); the flat ones in the library are only for what
3D does not show better.

## T1. 3D is the main picture
- Most scenes (at least two thirds, the hook always) use a 3D template: net3d, stack3d, racks3d, globe3d, object3d.
- Flat templates (counter, chart, table, phone, browser, compare, qr) only for a number that is the point, a real table or screen, a
  side-by-side comparison, a QR code. Never two flat scenes in a row.
- Pick by what the sentence is about: machines talking to each other = net3d; the inside of one thing, in layers = stack3d; scale, many
  servers, capacity, a failure among many = racks3d; distance, regions, latency, where data travels on the planet = globe3d; the machine
  itself and its parts = object3d.

## T2. Real machines, real places
- net3d nodes are the real machines (server, database, phone, router, load balancer, cache, cloud...), or a product by its name (redis,
  postgres, kafka, nginx, aws...). Up to 5 nodes read best; 7 is the most.
- globe3d points carry their REAL latitude and longitude. Never invent a place.
- object3d parts are named in the order the voice names them, each with a "part" step on the word that names it.

## T2b. Every component, every cable (owner, 2026-12-21: "the cables are not shown ... very minimal graphics ... all the components are not shown on the video")
- Every machine, place or part a sentence names is ON SCREEN in that scene as its own real model: the phone, the router, the ISP, the
  exchange, the landing station, the ship, the repeater. Never leave one out, never stand in a plain box for it (the check refuses a
  kind with no model).
- Things that are connected are drawn connected: in net3d, every pair that talks has a link with its real cable kind (fibre, copper,
  undersea, ethernet, power; wifi, 5g or satellite through the air). A net3d scene with two or more machines and no links is a failed scene.
- A video about the internet's physical path (cables, the sea, continents, latency) draws the cables: globe3d with "cables" (real routes,
  real places), net3d with ground "sea" for the sea floor, object3d kind "cable" to cut one open. Never stack3d slabs for a cable.
- Prefer 3-5 machines per net3d scene to 2: a full, busy picture. Use "cut" when the voice says a cable breaks.

## T3. Movement
- The camera already turns slowly on its own; use "focus" (or "zoom" in object3d) at most once a scene, on the word that names the thing.
- Something moves on every sentence: a packet ("send"), a light, a failure, racks switching on ("fill"), the stack opening ("explode"),
  a part named, a number running ("count").
- The last scene returns to the hook's machines, now resolved (the same template and nodes).
<!-- end -->
