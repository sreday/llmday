/* The WhatsApp bubble's chats for a day or a season (the dates are in community.js); the same file on the three day sites. One chat per line; m = Monkey, l = Llama, p = Platypus, c = Space Corgi. After a change,
   raise V in community.js. No real people, companies or claims about the group. */
waCommunity("days", {
  "Mondays": [
    ["m:Inbox: 214 pages, all waiting politely.", "c:Did they queue up nicely?", "m:In a dead letter queue.", "p:I'll read them aloud. Like a story.", "l:Chapter one: It Was a Dark and Stormy Cron."],
    ["l:Who merged on Friday at 17:58?", "p:The timestamp says me.", "m:The commit says \"tiny tweak\".", "c:The diff says 3,000 lines.", "p:2,990 of them are the lockfile!"],
    ["c:Found a comment: TODO fix by Monday.", "p:Easy. It's Monday!", "m:git blame says 2017.", "l:It never said which Monday."],
    ["m:Logins fall over at 9:00 sharp. Every week.", "l:Cosmic rays, probably.", "m:It's everyone opening a laptop at once.", "p:Easy. Add jitter!", "c:I'll ask people to wake up with jitter."],
    ["m:Where are the pager handover notes?", "l:Here! \"Quiet weekend.\"", "m:There were nine incidents.", "l:Quiet ones. Nobody phoned.", "c:I phoned. Nine times."],
    ["l:My password expired on Sunday.", "p:Self-service reset! One click.", "l:It asks for my old password.", "c:The one that expired?", "m:Working as designed."],
    ["p:Sprint planning! How many points?", "l:Thirteen. It's easy.", "m:You said that about the last one.", "c:What's a point actually worth?", "p:Nobody has ever known. Eight?"],
    ["p:Found my Friday work! It's in git stash.", "l:Which entry?", "p:One of 41.", "c:Did you name them?", "p:Git did! All \"WIP on main\"."],
    ["c:I have 400 notifications.", "p:From what?", "c:A repo I watched once.", "m:Unwatch it.", "c:And miss the bots arguing?"],
    ["l:38 dependency pull requests overnight!", "c:Who sent them?", "l:The bot. All green!", "p:Merging them all now!", "m:Each one conflicts with the other 37."],
    ["p:The weekly cron job ran every minute.", "m:Two stars where the zeros were.", "c:1,440 runs by midnight. I'm counting.", "l:Still technically weekly."],
    ["m:Did the weekend batch job finish?", "p:Green tick!", "m:What did it process?", "l:Zero rows. Very fast!", "c:I also finish quickest when the bowl's empty."],
    ["c:Where did node seven go?", "m:Spot capacity. Reclaimed at 4am.", "l:It got a warning first!", "p:Sent to node seven."],
    ["p:Name one nice thing about Mondays.", "l:They're idempotent!", "m:Meaning it's safe to run one twice.", "c:Please don't run it twice."],
    ["l:My laptop rebooted itself for updates.", "m:Mid-migration? Over SSH?", "l:Tmux is for pessimists.", "c:How far did it get?", "m:Table 12 of 20. It's a mermaid now."]
  ],
  "Fridays": [
    ["p:Read-only Friday! I can look, not touch.", "l:Can I lean on it?", "m:No leaning.", "c:Can I sniff it?", "m:Sniffing is a write."],
    ["l:One-line fix, merging at 16:55.", "m:Which line?", "l:The connection string.", "c:I'm moving to a higher orbit.", "p:Cancelling my dinner."],
    ["m:Release queued for 00:01 on Monday.", "p:You're learning!", "m:The scheduler runs in UTC.", "c:So, Sunday night for us?", "l:Monday somewhere. Ship it."],
    ["c:Who's on call this weekend?", "l:The rota says \"TBD\".", "p:Is TBD nice?", "m:TBD is me. It's always me."],
    ["l:Finished everything on my list!", "p:All of it?", "l:I shortened the list.", "c:Can you shorten mine?", "p:Leadership material, both of you!"],
    ["p:Demo time: the new dashboard!", "m:Why is it all zeros?", "p:Live data. Nobody's working.", "c:So it's accurate.", "l:Ship the screenshot."],
    ["m:Don't worry, it's behind a flag.", "l:So it's safe!", "m:The flag defaults to on.", "p:And the flag service is down.", "c:So it's in front of the flag?"],
    ["p:Database migration tonight. Low traffic!", "m:Low staff, too.", "l:I'll be there. Spiritually.", "c:I'll be overhead. Literally.", "m:So it's me and the database. Again."],
    ["l:Can I bump one library before I go?", "m:Which one?", "l:Just a minor version.", "p:It pulls in 312 others.", "c:That's not a bump. That's moving house."],
    ["m:Everyone out by five. No heroics.", "l:Define heroics.", "m:Anything with \"quick\" in it.", "c:Is a quick walk heroics?", "m:No. Go. Take the llama."],
    ["c:Timesheet reminder! What did you do all week?", "m:Forty hours of \"incident\".", "p:Forty hours of \"meetings about the incident\".", "l:I put \"thinking\". It got approved."],
    ["l:Weekend plan: write my own database.", "p:From scratch?", "l:How hard can storing things be?", "c:I keep mine in a hole. No issues.", "m:Ask me after your first power cut."],
    ["c:Handover time! What's the pager like?", "m:The 3am alert fixes itself.", "p:So we can ignore it?", "m:Once it's woken you, yes.", "l:That's not an alert. That's a personality."],
    ["p:Last one out, scale staging to zero!", "l:Done. Which one was staging?", "m:The one called prod-new.", "c:I heard a fan stop somewhere.", "p:Have a lovely break, everyone!"],
    ["c:What time is it down there?", "m:Friday.", "l:That's not a time.", "m:It's a feeling.", "c:Up here it's Friday every 90 minutes."]
  ],
  "Weekends": [
    ["p:Touched grass today!", "c:Was it good grass?", "p:Great graphics, no docs.", "m:Any bugs?", "p:Several. I ate them."],
    ["m:3am. Disk at 99 percent.", "l:Did you fix it?", "m:Deleted logs from 2019.", "c:Anything nice in them?", "m:A warning that this would happen."],
    ["l:Weekend project: a home lab!", "p:How small?", "l:Four servers in the wardrobe.", "c:Where do your jumpers go?", "l:They're the cooling."],
    ["m:Lazy day. Fixed the home wifi.", "l:Did you restart it?", "m:I held a postmortem.", "c:Who came?", "m:The router. It didn't apologise."],
    ["c:I chased my tail for an hour.", "p:Did you catch it?", "c:Nearly. It's eventually consistent.", "m:That's a retry loop with no limit.", "c:I added backoff. Now I nap between laps."],
    ["l:Laptop open at the cinema. On call.", "m:How was the film?", "l:Exit code 137. Ran out of memory.", "c:The film or the pod?", "l:Both. I missed the ending."],
    ["p:Saturday rule: no laptops, no phones.", "l:Smartwatch?", "p:Allowed.", "c:It's buzzing on your wrist.", "m:So now the pager is jewellery."],
    ["c:Why is the work chat busy on a Sunday?", "l:I'm not working. I'm visiting.", "p:With a pull request?", "l:A visiting pull request.", "m:Leave it on the doorstep. I'll look in a week."],
    ["p:Slept fourteen hours. Platypus normal!", "c:Uninterrupted?", "p:Mostly REM. Very vivid YAML.", "m:I got four. In forty-minute chunks.", "l:That's not sleep. That's polling."],
    ["p:Spent all day reorganising my dotfiles!", "m:How long?", "p:Nine hours. My prompt is purple now.", "c:Does it save time?", "p:Two seconds a day. Break-even in 40 years!"],
    ["l:I built a spreadsheet to plan my rest.", "c:How's the rest going?", "l:Row 3 depends on row 3.", "p:Circular reference!", "m:A plan that never runs. My favourite kind."],
    ["c:Side project: a squirrel tracker.", "l:What does it run on?", "c:Kubernetes. Three nodes.", "m:For one squirrel?", "c:High availability. He's fast."],
    ["m:Board game night. Who's the bank?", "l:Me!", "m:I'll audit the bank.", "p:Llama is printing money again.", "l:The bank autoscales."],
    ["l:Sunday project: learning to cook.", "p:What did you make?", "l:Smoke.", "m:I got the alert.", "c:Me too. From orbit."],
    ["c:My smart fridge is updating its firmware.", "l:Mid-sandwich?", "c:The door won't open till it's done.", "m:Stuck rollout. Very lifelike.", "p:I'll guard the sausages."]
  ],
  "Christmas, December 1-24": [
    ["m:Code freeze begins at midnight.", "l:So I have six hours!", "m:That's not how a freeze works.", "p:It's exactly how it works, sadly.", "c:I'm making snow angels in the merge queue."],
    ["p:Who's on call on the 25th?", "l:Let's draw names from a hat.", "m:There's one name in the hat.", "c:Is it yours?", "m:It's my handwriting, too."],
    ["c:Advent calendar, door one!", "l:What's behind it?", "c:A ticket from last December.", "m:Still open?", "p:It has seniority now."],
    ["l:How does Santa do it all in one night?", "p:Edge caching. Presents near the chimney.", "c:And the naughty list?", "m:Cached since 1823. Nobody invalidates it."],
    ["p:The intern volunteered for holiday cover!", "m:Alone?", "p:With admin rights, for safety.", "l:Safety for whom?", "c:I'll watch from orbit. With binoculars."],
    ["l:Can I sneak one fix in before the freeze?", "m:Is it a fix?", "l:For a feature I haven't built yet.", "p:A pre-fix!", "c:That's a feature in a Santa hat."],
    ["p:Secret Santa drew me Monkey!", "l:What's the gift?", "p:One night of unbroken sleep.", "m:You can't wrap that.", "c:I'll sit on your pager. Gift-wrapped."],
    ["l:I sent Santa my wish list in YAML.", "c:And?", "l:He skipped the line \"country: NO\".", "m:YAML 1.1 read it as false.", "p:Poor Norway. Off the list again."],
    ["m:Year-end budget meeting.", "p:Spend it or lose it?", "l:I bought 64 GPUs.", "c:For what?", "l:Spending it."],
    ["p:The flaky login test. Fix it before the break?", "m:Moved to Q1.", "c:Which Q1?", "m:Same one as last year.", "l:It's a tradition now. Like pudding."],
    ["l:Office party! I'm bringing a demo.", "p:To a party?", "l:It crashes in red and green.", "m:So it's on theme, finally.", "p:I'll bring tinsel for the stack trace!"],
    ["m:Shopping traffic is up eight times.", "l:Autoscaling is on!", "m:With a limit of three.", "c:Who set three?", "l:A cautious llama. In June."],
    ["c:Four more sleeps!", "p:Async or blocking?", "l:Sleep is a blocking call. Bad design.", "m:Blocking. Please just sleep."],
    ["p:All my presents are wrapped!", "l:In what?", "p:A wrapper around a wrapper.", "c:I opened one. Wrappers all the way down.", "m:Seven layers in, it's a config file."],
    ["c:Is your tree still standing?", "p:Up since December 1!", "l:No restarts?", "p:One fall. Self-healed.", "m:Your cat calls that chaos testing."]
  ],
  "Christmas, December 25-28": [
    ["m:Christmas morning. Graphs perfectly flat.", "c:Peaceful!", "p:Or the metrics agent died.", "l:Don't check. Let us have this.", "m:I'm not checking. I'm looking near it."],
    ["l:Is there a limit on mince pies?", "m:I set an alert at six.", "c:And?", "p:It's been firing for hours.", "l:Silenced till the 2nd."],
    ["p:On-call report from the sofa!", "m:Anything?", "p:One page. Gravy overflow.", "l:Did you scale the boat?", "c:I licked the incident. Resolved."],
    ["l:Got a smart speaker for Christmas!", "p:Set up yet?", "l:It wants an account, an app and an update.", "m:So, an onboarding funnel.", "c:I'm playing with the box."],
    ["c:Who's full?", "l:Disk at 98 percent.", "p:Resize the volume!", "m:You can't shrink it back after.", "l:There's trifle? Make it 99."],
    ["l:Grandma asked me to fix her printer.", "m:Classic holiday on-call.", "l:I told her I do AI.", "c:So you fixed it?", "p:It's printing poems now."]
  ],
  "New Year, December 29 - January 5": [
    ["p:The app thinks it's next year already.", "m:It's December 29.", "l:Someone wrote YYYY, not yyyy.", "c:Week-based year! I love time travel.", "m:I don't."],
    ["l:Which time zone do we party in?", "p:All of them! Even the 45-minute ones.", "m:Someone has a 45-minute offset?", "c:Nepal. I wave on the way past.", "l:Midnight 38 times. I'm pacing myself."],
    ["m:A certificate expired at 00:00:01.", "l:Who picks New Year as an expiry date?", "m:Someone who thought ten years was forever.", "p:It nearly was!", "c:Happy New Year from the old certificate."],
    ["p:Resolution: write tests first.", "l:Mine too!", "m:Show me one.", "l:It's in the backlog. With the others.", "c:Mine: assert corgi == good. Passes."],
    ["m:Resolution: fewer alerts this year.", "p:And if you fail?", "m:I'll be notified.", "c:At 3am.", "l:Twice, for redundancy."],
    ["m:Third time today I've typed last year.", "p:Muscle memory! Fixed by February.", "l:I hardcoded mine. The footer says 2014.", "c:Retro! Like light from old stars."],
    ["l:New year, new gym membership!", "c:How's the gym?", "l:Lovely sign-up page.", "m:That counts as cardio.", "p:Day two: you churned."],
    ["c:Twelve tests failed overnight. Nobody pushed.", "m:The fixture date was December 31.", "l:I picked one far in the future!", "p:You picked it in March.", "l:It felt very far at the time."],
    ["p:Countdown! Ten, nine...", "m:Is this a launch?", "p:It's the new year!", "c:Launches are my thing! Where's the rocket?", "m:Can we roll back to summer?"]
  ],
  "Valentine's Day, February 14": [
    ["l:Roses are red, violets are blue,", "m:The build is red.", "p:The error rate's red.", "c:Dogs can't see red. All green from here!"],
    ["p:Llama hasn't pushed in a fortnight. Is it love?", "l:I'm just not ready to commit.", "m:Forty stashes. All called \"maybe\".", "c:And one branch called \"we-need-to-talk\"."],
    ["c:Happy Valentine's! I sent you all a heartbeat.", "m:Every thirty seconds?", "c:Since six this morning.", "p:The sweetest keepalive.", "l:I missed two and you marked me dead."]
  ],
  "Easter, Good Friday to Easter Monday": [
    ["p:Easter egg hunt! In the codebase.", "c:Found one! A comment: \"temporary, 2009\".", "l:Delete it. Easter clean-up.", "m:Leave it. It's load-bearing."],
    ["l:Who ate the Easter chocolate?", "m:Blameless, please.", "p:It was me.", "c:Root cause: a process let a platypus near the eggs."],
    ["c:I'll take the Easter on-call!", "m:You lose signal every ninety minutes.", "c:Only for ten of them.", "l:That's better than our SLO."],
    ["m:Who put a rabbit in the message queue?", "l:Only one. On Thursday.", "p:No idempotency key.", "c:There are four hundred rabbits now.", "l:Technically, that's at-least-once."],
    ["l:All my eggs are in one basket. A really good one.", "m:Where's the replica?", "l:Same basket. For latency.", "c:I'm guarding it!", "p:Corgi, why is there yolk on your nose?"],
    ["p:I've hidden eggs all over the office!", "m:How many?", "p:No idea. I didn't keep a state file.", "c:I can smell twelve.", "m:We'll find the thirteenth in July."]
  ],
  "UK bank holiday weekends in May and August": [
    ["m:Only one person understands the VPN.", "p:Where are they?", "m:A campsite in Cornwall. No signal.", "c:I have signal. I don't understand the VPN.", "l:I'll guess. How hard can routing be?"],
    ["p:Packed sun cream and a raincoat for the weekend.", "l:Which will you need?", "m:Both. By eleven.", "c:From up here it's one cloud. The size of Wales."],
    ["c:Why do trains stop every bank holiday?", "p:Planned engineering works.", "m:A real maintenance window. Announced weeks ahead.", "l:We announce ours in the postmortem."],
    ["l:Merging at 5pm Friday, then off till Tuesday!", "c:Who's watching it?", "l:The pager.", "m:The pager is me.", "p:Reverted. Enjoy your caravan, Monkey!"],
    ["p:The seaside is full. Every car park.", "l:Just add more lanes!", "c:They did. More cars came.", "m:Like giving the data team a bigger cluster."],
    ["m:Long weekend rota is out.", "p:Who's on?", "m:Corgi.", "c:I've packed snacks and the runbook.", "l:Which runbook?", "c:The one that says \"ring the monkey\"."]
  ],
  "Europe, May 1 (from April 29)": [
    ["l:May Day. Half of Europe is off.", "m:Including the half with the admin password.", "p:Can't we reset it?", "c:The reset email goes to them too."],
    ["c:Mayday! Mayday!", "m:Paging everyone. What's down?", "c:Nothing! It's May Day. Happy May Day!", "p:You just paged nine people on their day off.", "l:Fastest ack times all year."],
    ["c:Why is everyone off the day before, too?", "m:Bridge day.", "c:Is that a network thing?", "l:It bridges a holiday to a weekend. Layer two of rest."]
  ],
  "Europe, all of August": [
    ["l:I've emailed eleven people.", "p:Any replies?", "l:Eleven out-of-offices.", "m:Perfect response rate.", "c:Mine auto-replied to theirs. They're at 300 now."],
    ["m:This change needs two approvals.", "c:Who are the approvers?", "l:Both at a lake.", "m:And their deputies?", "p:Same lake. Same pedalo."],
    ["m:Anomaly alert: traffic is down 60 percent.", "l:Outage?", "m:August. The model was trained on March.", "p:Who trained it?", "l:Me. March felt representative."],
    ["c:A certificate expires on the 14th.", "m:Who owns the renewal?", "p:Someone in a tent until the 31st.", "l:I'll renew it! I've read about certificates.", "m:That's how the last one expired."],
    ["p:August stand-up! Who's here?", "c:Me!", "m:Me, sadly.", "l:Me, from a sunbed.", "p:Three of five. Quorum! We can elect a leader.", "m:Not it."],
    ["l:Where's the runbook for the billing cluster?", "m:In one person's head.", "c:And where's the head?", "m:Sardinia.", "p:Their auto-reply says \"see the runbook\"."]
  ],
  "Summer holidays, July and August (UK, Europe, US)": [
    ["p:Beach bag: towel, hat, work laptop.", "m:Leave one at home.", "p:Fine. No hat.", "l:That's not the one.", "c:Never leave the towel. Ask any space traveller."],
    ["m:Handover notes for my fortnight off.", "c:Step one says \"don't touch anything\".", "p:And step two?", "m:\"If you did, the rollback is on page nine.\"", "l:There is no page nine."],
    ["m:I'm sunburnt everywhere except a rectangle.", "p:Laptop shaped?", "m:Laptop shaped.", "c:Was the lid open or closed?", "m:Open. All fourteen days."],
    ["l:Holiday mode on. I'm unreachable.", "c:You just reacted to the incident channel.", "l:That was a stale cache.", "p:A stale cache with a thumbs-up."],
    ["p:What's your hotel like?", "m:Five nines.", "l:Stars?", "m:Nines. Two generators, separate supplies.", "c:Does it have a pool?", "m:I didn't ask."],
    ["m:My flight's delayed. Again.", "p:How long?", "m:The board just says \"soon\".", "c:I can see your plane. It's in a hangar.", "l:I know that status page."],
    ["p:I'm tethered to my phone on a lilo.", "m:Why?", "p:Someone sent \"got a sec?\".", "l:What did they want?", "p:\"Are you on holiday?\""],
    ["l:Summer intern starts Monday!", "c:What's the project?", "l:Rewrite the legacy auth service.", "m:In ten weeks?", "p:It's a summer tradition! Like wasps."],
    ["c:It's 38 degrees down there!", "m:Server room's at 34.", "p:I'm throttling. Hence the paddling pool.", "l:Can we put the GPUs in the pool?"]
  ],
  "US, Fourth of July (July 2-4)": [
    ["c:Why's everyone so happy about explosions?", "p:Tonight they're supposed to blow up.", "l:Scheduled, announced, and everyone watches.", "m:Finally, an explosion with a change request."],
    ["m:Brisket's been stuck at 160 since noon.", "l:Broken thermometer?", "m:It's the stall. Totally normal.", "c:Can I eat it while it's stalled?", "p:The backup job does that too. Then it ends at 4am."],
    ["p:Corgi, are you okay with fireworks?", "c:Up here there's no air. They're silent.", "l:Silent explosions. Like a failed cron job.", "m:Those I hear about in March."],
    ["p:I put flags all over the house!", "m:Feature flags or real ones?", "p:Real ones. Some have been up since 2019.", "c:Like ours! Nobody remembers what they do."],
    ["l:I entered the hot dog contest.", "c:How many?", "l:Nine. Then my stomach returned 429.", "p:Too many requests. Retry after?", "l:Labor Day."],
    ["c:The site wished me happy Fourth in April.", "m:A parser read 07/04 day-first.", "p:Day-month or month-day?", "l:Year-month-day. ISO 8601.", "c:Or celebrate twice! I vote twice."]
  ],
  "US, Labor Day weekend": [
    ["l:Labor Day road trip?", "p:I'll drive! I know a golden path.", "c:Is it paved?", "m:Last time it was a dirt track with a README."],
    ["p:Final cookout of the summer.", "l:Summer is deprecated?", "m:End of support is Monday.", "c:But I only just migrated to it!"],
    ["l:No meetings until Tuesday!", "m:Tuesday has nine meetings now.", "p:One's called \"sync about the syncs\".", "c:A thundering herd, but with calendars."]
  ],
  "Halloween, October 25-31": [
    ["p:Costume ideas for Halloween, anyone?", "l:A legacy system.", "m:Terrifying. Nobody dares touch it.", "c:I'll go as its documentation. Nobody will see me."],
    ["m:Something's eating a whole CPU core.", "l:A ghost?", "m:A server nobody owns. Named \"test-do-not-use\".", "c:I'll sniff it out.", "p:Don't unplug it. Last time payroll stopped."],
    ["l:Trick or treat, everyone?", "p:What's the trick?", "l:I have root access.", "m:Give the llama all the candy."],
    ["c:Something rings a bell at 3:17 every night.", "m:Haunted cron job.", "p:Who wrote it?", "m:The comment says \"don't delete, ask me\".", "l:Ask who?"],
    ["p:I carved a flame graph into my pumpkin!", "c:Why is one side so tall?", "p:That's the regex.", "l:It's always the regex."],
    ["m:What's the scariest sound?", "l:A ghost?", "p:A wolf?", "c:The vacuum cleaner.", "m:\"Quick question.\""],
    ["l:I'm a zombie process this year.", "c:Scary! Can you be stopped?", "l:Kill me all you like. I'm already dead.", "p:I'll have a word with your parent."],
    ["c:Our servers are full of daemons!", "l:Should we get rid of them?", "p:Tried. They come back after every reboot.", "m:systemd sees to it. Restart=always."],
    ["c:I'm going as a ghost.", "m:A ghost what?", "c:A ghost node! In the cluster, never answers.", "p:That's not a costume. That's node seven."]
  ],
  "UK, Bonfire Night (November 5)": [
    ["m:Remember, remember, the fifth of November!", "c:Remember what?", "m:Someone tried to blow up prod in 1605.", "p:So every year we hold the postmortem. With fire.", "l:Blameless culture came later."],
    ["p:Bonfire's lit. What shall we burn?", "l:The 400-page architecture doc!", "c:Is anyone using it?", "m:No, but it's how the auditors sleep at night."],
    ["c:All of Britain is sparkling from up here.", "p:Ooh.", "l:Aah.", "p:Fire and forget. My favourite messaging pattern."]
  ],
  "US, Thanksgiving week": [
    ["c:I smell turkey! Is it ready?", "p:It's 90 percent done.", "l:It was 90 percent an hour ago.", "m:Like every migration."],
    ["l:What are we thankful for?", "c:All of you!", "p:The rollback button.", "m:Backups.", "l:Tested backups?", "m:Let's not ruin dinner."],
    ["p:How many guests?", "m:Twelve.", "l:I invited the team.", "c:And their plus-ones!", "p:Forty-one. Autoscale the gravy."],
    ["l:Thanksgiving plan: I only eat the sides.", "p:Me too.", "c:I only eat what falls on the floor.", "m:Then who ordered a 20-pound turkey?", "l:It was the default value."],
    ["m:Change freeze starts Wednesday.", "l:Can I sneak one in on Tuesday?", "m:That's why it starts Monday now.", "c:It starts earlier every year. Like the decorations."],
    ["l:Leftovers for five days!", "m:Turkey TTL is three days.", "c:I'll handle eviction.", "l:Corgi's eviction policy: most delicious first."]
  ],
  "Black Friday to Cyber Monday": [
    ["m:Do not deploy until Tuesday.", "l:Not even a typo fix?", "m:The last typo fix took down checkout.", "p:We fixed \"recieve\". The API wanted it spelled wrong."],
    ["l:Got a GPU in the sale! Half price!", "p:Nice! What did it cost?", "l:All my money.", "m:And at full price?", "l:Twice all my money."],
    ["c:The autoscaler just added 200 nodes!", "p:Is traffic up that much?", "c:No, they keep failing health checks.", "m:The health check queries the database.", "l:Which is busy. Being health-checked."],
    ["p:Cache hit rate: 99 percent!", "m:And the 1 percent that misses?", "p:Just checkout.", "l:So cache checkout too!", "c:We did last year. Everyone got the same basket."],
    ["p:Load test passed at ten times last year!", "m:What did the virtual users do?", "p:Opened the homepage. From cache.", "c:And then?", "p:Opened it again.", "m:So we're ready for ten million window shoppers."],
    ["c:Why is Cyber Monday on a Monday?", "p:People shop from their work laptops.", "m:Through the office proxy.", "l:So half the orders come from one IP.", "m:And our rate limiter just banned a whole bank."]
  ]
});
