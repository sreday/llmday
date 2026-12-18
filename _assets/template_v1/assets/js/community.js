/* WHATSAPP COMMUNITY BUBBLE (Marek 2026-12-18): the WhatsApp logo, bottom right; it opens a small panel where the
   three mascots chat (made-up conversations) above one big "Join WhatsApp Community" button.
   - Same file in sreday, llmday and platformday: change it in one, copy it to the others. The brand comes from the tag:
     <script defer src="assets/js/community.js" data-brand="sreday"></script> at the end of each _base.html.
   - Never shown on pages with a noindex robots tag (sponsorship, host, ambassadorship...).
   - Nothing here is a real message: no real people, companies or claims about the group. Keep it that way.
   - Pictures: assets/images/community/ (<mascot>.png the
     talking animals, the same ones as on the Snore cards). */
(function () {
  var tag = document.currentScript;
  if (!tag || !document.body.attachShadow) return;
  var robots = document.querySelector('meta[name="robots"]');
  if (robots && /noindex/i.test(robots.content)) return;

  var JOIN = 'https://chat.whatsapp.com/KS1ce0jAHmNGAiOAoZG6zo';
  var IMG = tag.src.replace(/js\/community\.js.*$/, 'images/community/');
  var V = '?v=2';                                  // bump when a picture changes
  var WHO = { m: 'Monkey', l: 'Llama', p: 'Platypus' };

  var BRANDS = {
    sreday: { me: 'm', color: '#713660', chats: [
      ['pager alert', ['l', 'Why do you look so tired?'], ['m', 'The pager went off at 3am.'], ['p', 'What was it?'], ['m', 'An alert saying all alerts are working.'], ['l', 'Well. It was right.']],
      ['nines', ['p', 'We reached five nines!'], ['m', 'Over a year?'], ['p', 'Over lunch.'], ['l', 'Still counts. Who brought cake?']],
      ['dns', ['p', 'Why is the site down?'], ['m', 'It was DNS.'], ['l', 'You have not looked yet.'], ['m', 'I do not need to look.'], ['p', 'Looked. It was DNS.']],
      ['postmortem', ['l', 'What is a blameless postmortem?'], ['m', 'We never say who did it.'], ['p', 'We say "a platypus".'], ['l', 'That feels specific.'], ['p', 'It does.']],
      ['dashboard', ['p', 'My dashboard is all green.'], ['m', 'Nice!'], ['p', 'I painted it.'], ['m', 'We need to talk about observability.']],
      ['deploy', ['m', 'New rule: no deploys on Friday.'], ['l', 'What about Thursday, 11:58pm?'], ['m', 'You scare me.'], ['l', 'I ship fast.']],
      ['alert', ['l', 'We have 412 alerts open.'], ['m', 'How many matter?'], ['l', 'Two.'], ['p', 'Which two?'], ['l', 'That is alert 413.']],
      ['runbook', ['p', 'Do we have a runbook for this?'], ['m', 'Yes. Step 1: stay calm.'], ['p', 'And step 2?'], ['m', 'It links to step 1.']],
      ['budget yaml', ['p', 'How is our error budget?'], ['m', 'I spent it all.'], ['l', 'On what?'], ['m', 'One config change. A tab, not a space.']],
      ['restart', ['l', 'Can we turn it off and on again?'], ['m', 'It is a distributed system.'], ['l', 'Can we turn them all off and on again?'], ['p', 'Llama for CTO.']],
      ['chaos', ['l', 'What was that noise?'], ['m', 'A chaos experiment.'], ['p', 'Planned?'], ['m', 'We are calling it planned.'], ['l', 'Learned a lot?'], ['m', 'So, so much.']],
      ['status', ['p', 'The status page says all good.'], ['l', 'The site is down.'], ['p', 'The status page is up.'], ['m', 'Technically correct.']],
      ['backup', ['l', 'Do we have backups?'], ['m', 'Every night!'], ['l', 'Have we ever restored one?'], ['m', 'Good night!']],
      ['latency', ['l', 'The site feels slow.'], ['m', 'Which percentile?'], ['l', 'Me. I am the percentile.'], ['p', 'Page someone for the llama.']],
      ['certificate', ['p', 'The certificate expired.'], ['m', 'We had a reminder.'], ['p', 'Where?'], ['m', 'On the site with the certificate.']],
      ['automation', ['l', 'What did you do all month?'], ['m', 'I automated a five-minute task.'], ['p', 'Did it pay off?'], ['m', 'It will, in 2071.']],
      ['oncall pager', ['l', 'How was your on-call week?'], ['m', 'Quiet.'], ['p', 'You said the word.'], ['m', 'I take it back.'], ['l', 'Too late. It is ringing.']],
      ['cache', ['p', 'Did you clear the cache?'], ['l', 'Which one?'], ['p', 'There is more than one?'], ['m', 'Sit down, platypus.']],
      ['logs', ['l', 'Found it in the logs!'], ['m', 'What does it say?'], ['l', '"Something went wrong."'], ['p', 'Helpful.']],
      ['traffic', ['p', 'Traffic is up ten times!'], ['m', 'We are famous?'], ['p', 'It is one bot.'], ['l', 'A loyal fan.']],
      ['rollback', ['m', 'Rolling back.'], ['l', 'To which version?'], ['m', 'The one that worked.'], ['p', 'We had one?']],
      ['incident', ['p', 'There are 40 people on the incident call.'], ['m', 'Who is fixing it?'], ['p', 'Everyone is listening.'], ['l', 'I brought snacks.']],
      ['kubernetes', ['l', 'My pod keeps crashing.'], ['m', 'What did you change?'], ['l', 'Nothing.'], ['m', 'What did you change, llama?'], ['l', 'Everything.']],
      ['cron clock', ['p', 'Why did the cron job run twice?'], ['m', 'The clocks went back.'], ['l', 'So it was early and late.'], ['m', 'On average, on time.']]
    ] },
    llmday: { me: 'l', color: '#26986A', chats: [
      ['agent', ['m', 'Did your agent finish the task?'], ['l', 'Yes!'], ['m', 'The one you gave it?'], ['l', 'No. A different one.'], ['p', 'Initiative. I like it.']],
      ['context', ['p', 'How big is your context window?'], ['l', 'A million tokens.'], ['p', 'And what did I ask you yesterday?'], ['l', 'Who are you?']],
      ['demo', ['m', 'Is it production ready?'], ['l', 'It works in the demo.'], ['m', 'Is it production ready?'], ['l', 'It is a very good demo.']],
      ['prompt', ['p', 'What is the perfect prompt?'], ['l', '"Please."'], ['m', 'And it works?'], ['l', 'Better than the 4-page one.']],
      ['gpu bill', ['m', 'Why is the GPU bill so high?'], ['l', 'We are learning.'], ['m', 'We, or the model?'], ['l', 'Mostly the bill.']],
      ['evals', ['p', 'Did you write any evals?'], ['l', 'I looked at it and nodded.'], ['p', 'So, vibes.'], ['l', 'Two nods. That is a benchmark.']],
      ['rag', ['m', 'Did our RAG find the right document?'], ['l', 'Yes!'], ['m', 'And the answer?'], ['l', 'From a different document.'], ['p', 'So close.']],
      ['chatbot', ['m', 'The bot told a customer we sell boats.'], ['l', 'Do we?'], ['m', 'No.'], ['p', 'Is there demand?'], ['m', 'Three orders so far.']],
      ['temperature', ['l', 'I set the temperature to 2.'], ['p', 'How is it going?'], ['l', 'Purple. Seventeen. Alpaca.'], ['m', 'Put it back.']],
      ['finetune prompt', ['p', 'Fine-tune or prompt?'], ['l', 'Prompt first.'], ['p', 'And then?'], ['l', 'A longer prompt.'], ['m', 'And then?'], ['l', 'Cry. Then fine-tune.']],
      ['identity', ['m', 'Are you an AI?'], ['l', 'I am a llama.'], ['m', 'That does not answer it.'], ['l', 'It really does not, no.']],
      ['calendar', ['p', 'Why are you still at work?'], ['l', 'An AI runs my calendar.'], ['p', 'And?'], ['l', 'It declined my holiday.'], ['m', 'Did it say why?'], ['l', 'Conflicts with work.']],
      ['hallucination', ['m', 'Does the model cite its sources?'], ['l', 'Three papers!'], ['m', 'Are they real?'], ['l', 'The titles are lovely.'], ['p', 'I would read them.']],
      ['guardrails', ['p', 'We added guardrails.'], ['m', 'Do they work?'], ['p', 'It now refuses to say hello.'], ['l', 'Very safe.']],
      ['tokens bill', ['m', 'Why is the answer so long?'], ['l', 'It likes to be thorough.'], ['m', 'We pay per token.'], ['l', 'It is very thorough.']],
      ['release', ['p', 'A new model came out!'], ['l', 'I just moved us to the last one.'], ['p', 'That was this morning.'], ['m', 'So, legacy.']],
      ['vectors', ['p', 'Who are you close to in vector space?'], ['l', 'Alpaca.'], ['p', 'And me?'], ['l', 'You are next to "error".'], ['m', 'Fair.']],
      ['agent meeting', ['m', 'What are your five agents doing?'], ['l', 'Holding a meeting.'], ['p', 'Just like us!'], ['l', 'Theirs has an agenda.']],
      ['laptop', ['p', 'I run the model on my laptop.'], ['l', 'Is it fast?'], ['p', 'It is warm.'], ['m', 'Good for winter.']],
      ['reasoning', ['m', 'It has been thinking for two minutes.'], ['l', 'It is reasoning.'], ['m', 'I asked what day it is.'], ['p', 'Deep question.']],
      ['json', ['l', 'I asked for JSON only.'], ['p', 'What did you get?'], ['l', '"Sure! Here is your JSON."'], ['m', 'Classic.']],
      ['data', ['p', 'Is your training data clean?'], ['l', 'I washed it twice.'], ['p', 'And the labels?'], ['l', 'They came off in the wash.']],
      ['injection', ['m', 'Someone told the bot to ignore its instructions.'], ['l', 'Did it?'], ['m', 'It thanked them.'], ['p', 'So polite.']],
      ['tests', ['p', 'Did the AI fix the failing tests?'], ['l', 'All of them!'], ['p', 'How?'], ['l', 'It deleted them.'], ['m', 'Zero failures. Well done.']]
    ] },
    platformday: { me: 'p', color: '#E2971D', chats: [
      ['goldenpath', ['m', 'Is anyone on the golden path?'], ['p', 'Two people. One is lost.'], ['l', 'Still counts as traffic.'], ['p', 'I will add a sign.']],
      ['database ticket', ['l', 'How do I get a new database?'], ['p', 'One click!'], ['l', 'Which one?'], ['p', 'After the form, the ticket and the meeting.']],
      ['docs portal', ['l', 'What is in our portal?'], ['p', 'Everything.'], ['m', 'Where are the docs?'], ['p', 'Everything else.'], ['l', 'I will ask in the chat then.']],
      ['platform', ['m', 'What is a platform, really?'], ['p', 'Part duck, part beaver.'], ['m', 'That is a platypus.'], ['p', 'It works, do not touch it.']],
      ['yaml', ['l', 'I wrote 900 lines of YAML.'], ['p', 'What does it do?'], ['l', 'Deploys one button.'], ['m', 'Is it a nice button?'], ['l', 'It is indented wrong.']],
      ['developers', ['m', 'Do developers like the platform?'], ['p', 'They are our customers!'], ['m', 'So, do they like it?'], ['p', 'They built their own.'], ['l', 'So they are engaged!']],
      ['cluster kubernetes', ['m', 'How many clusters do we have?'], ['p', 'Officially?'], ['m', 'Oh no.'], ['p', 'Officially, four.']],
      ['access', ['l', 'Can I have admin rights?'], ['p', 'No.'], ['l', 'Just for five minutes?'], ['p', 'That is what the last llama said.']],
      ['selfservice', ['m', 'Is self-service live?'], ['p', 'Yes! Click the button.'], ['m', 'What happens then?'], ['p', 'I get a message.'], ['l', 'And then?'], ['p', 'I do it by hand.']],
      ['buildbuy', ['l', 'Build or buy?'], ['p', 'Yes.'], ['m', 'That is not how it works.'], ['p', 'We bought it. Then we built around it.']],
      ['onboarding', ['p', 'I removed a step from onboarding.'], ['l', 'Which one?'], ['p', 'Crying.'], ['m', 'Now that is developer experience.']],
      ['owner', ['m', 'Who owns this service?'], ['p', 'The catalog says "team".'], ['m', 'Which team?'], ['p', 'Just "team".'], ['l', 'Go team!']],
      ['terraform', ['l', 'I ran the plan.'], ['p', 'What did it say?'], ['l', '1 to add, 214 to destroy.'], ['p', 'Step away from the keyboard.']],
      ['build', ['m', 'How long is the build?'], ['p', 'Forty minutes.'], ['m', 'What does it do?'], ['p', 'Mostly it waits.'], ['l', 'Same.']],
      ['template', ['m', 'How many templates do we have?'], ['p', 'One, for every service.'], ['l', 'Just one?'], ['p', 'One each. So, 37.']],
      ['secret', ['m', 'Where do we keep the secrets?'], ['p', 'In the vault.'], ['m', 'And the key to the vault?'], ['l', 'Under the mat.']],
      ['cost', ['m', 'What costs us the most?'], ['p', 'A test from 2021.'], ['l', 'Did it pass?'], ['p', 'It is still running.']],
      ['staging', ['l', 'It works in staging.'], ['p', 'Staging is different.'], ['l', 'How different?'], ['p', 'It works.']],
      ['naming', ['m', 'What is the service called?'], ['p', '"New-final-v2".'], ['m', 'And the old one?'], ['p', '"New-final".']],
      ['migration', ['l', 'How is the migration going?'], ['p', 'It is 90% done!'], ['m', 'Since when?'], ['p', 'Since last spring.'], ['l', 'The other 90% is harder.']],
      ['survey developers', ['m', 'What did the developer survey say?'], ['p', 'That there are too many surveys.'], ['l', 'Useful data.'], ['p', 'I will send a survey about it.']],
      ['roadmap', ['m', 'What is on the roadmap?'], ['p', 'Everything.'], ['m', 'And this quarter?'], ['p', 'A new roadmap.']],
      ['upgrade', ['l', 'Can we skip this upgrade?'], ['p', 'We skipped the last four.'], ['l', 'So we are good at it.'], ['m', 'That is not a skill.']],
      ['kubernetes', ['p', 'You never need to see Kubernetes again.'], ['l', 'What is this error?'], ['p', 'That is Kubernetes.'], ['m', 'It misses you.']]
    ] }
  };
  /* chats for a day or a season, on all three sites: they only show on their dates, about every second chat.
     where: '' = everyone, or the visitor's region (uk, eu, us), read from the browser's time zone. Nothing is sent anywhere.
     All three animals speak in each of them, so that every site has its own coloured bubble. */
  var now;                                         // today at midnight, set before each pick
  function day(m, d) { return new Date(now.getFullYear(), m - 1, d); }
  function is(weekday) { return now.getDay() === weekday; }
  function from(m1, d1, m2, d2) { return now >= day(m1, d1) && now <= day(m2, d2); }
  function near(date, before, after) { var n = Math.round((now - date) / 864e5); return n >= before && n <= after; }
  function nth(m, weekday, n) { return day(m, 1 + (weekday - day(m, 1).getDay() + 7) % 7 + (n - 1) * 7); }
  function last(m, weekday) { var d = day(m + 1, 0); return day(m, d.getDate() - (d.getDay() - weekday + 7) % 7); }
  function easter() {
    var y = now.getFullYear(), a = y % 19, b = Math.floor(y / 100), c = y % 100, h = (19 * a + b - (b >> 2) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30,
      l = (32 + 2 * (b % 4) + 2 * (c >> 2) - h - c % 4) % 7, n = h + l - 7 * Math.floor((a + 11 * h + 22 * l) / 451) + 114;
    return day(Math.floor(n / 31), n % 31 + 1);
  }
  var CALENDAR = [
    { where: '', on: function () { return is(1); }, chats: [   // Mondays
      ['greeting', ['m', 'Good Monday, everyone.'], ['l', 'Is it?'], ['p', 'It is a Monday.'], ['m', 'I said what I could.']],
      ['notes', ['p', 'What did we do last Friday?'], ['l', 'I wrote it down.'], ['p', 'What does it say?'], ['l', '"Fix this on Monday."'], ['m', 'Oh no.']],
      ['inbox', ['l', 'I have 200 unread messages.'], ['m', 'Start from the top.'], ['p', 'Or mark them all as read.'], ['l', 'Platypus, you are a genius.']],
      ['coffee ticket', ['m', 'Coffee first, then the backlog.'], ['p', 'How many coffees?'], ['m', 'One per ticket.'], ['l', 'We need more beans.']],
      ['meeting', ['p', 'Monday stand-up! Who goes first?'], ['l', 'I am still sitting.'], ['m', 'I am still lying down.'], ['p', 'Great stand-up.']]
    ] },
    { where: '', on: function () { return is(5); }, chats: [   // Fridays
      ['restart', ['l', 'Who restarted prod?'], ['m', 'Define restarted.'], ['p', 'Define prod.'], ['l', 'I miss Friday.'], ['m', 'It is Friday.']],
      ['deploy', ['l', 'Small change, going out now.'], ['m', 'It is Friday.'], ['l', 'It is a very small change.'], ['p', 'Cancelling my dinner.']],
      ['plans', ['p', 'Any plans for the weekend?'], ['m', 'Sleep.'], ['l', 'Grass.'], ['p', 'Big weekend!']],
      ['keyboard', ['m', 'Nobody touch anything until Monday.'], ['l', 'Define touch.'], ['m', 'Llama.'], ['p', 'Taking the keyboard away.']],
      ['demo', ['l', 'Friday demo time!'], ['p', 'What are we showing?'], ['l', 'A loading screen.'], ['m', 'It loads nicely.']]
    ] },
    { where: '', on: function () { return is(6) || is(0); }, chats: [   // Weekends
      ['dashboard', ['l', 'It is the weekend. Why are you online?'], ['m', 'Just checking the graphs.'], ['p', 'For fun?'], ['m', 'They are good graphs.']],
      ['outside', ['p', 'I went outside today.'], ['l', 'How was it?'], ['p', 'Great graphics.'], ['m', 'Any bugs?'], ['p', 'Several. I ate them.']],
      ['laptop phone', ['m', 'No laptops this weekend.'], ['l', 'I am on my phone.'], ['m', 'No phones.'], ['p', 'Typing this from the fridge.']],
      ['project', ['l', 'Weekend project time!'], ['p', 'A small one?'], ['l', 'I bought a rack of servers.'], ['m', 'See you next year.']],
      ['restart postmortem', ['p', 'Lazy weekend?'], ['m', 'I fixed the home wifi.'], ['l', 'Did you restart it?'], ['m', 'I held a postmortem.']]
    ] },
    { where: '', on: function () { return from(12, 1, 12, 24); }, chats: [   // Christmas, December 1-24
      ['presents', ['p', 'Got your presents ready?'], ['l', 'Ordered, not delivered.'], ['m', 'Eventually consistent presents.'], ['p', 'Merry some day soon!']],
      ['freeze', ['m', 'Change freeze starts now.'], ['l', 'Even for the tree lights?'], ['m', 'Especially the tree lights.'], ['p', 'They are already blinking red.']],
      ['wishes pager', ['l', 'What do you want for Christmas?'], ['m', 'A quiet pager.'], ['p', 'A clean backlog.'], ['l', 'I asked for socks.']],
      ['santa staging', ['p', 'Santa delivers everything in one night.'], ['m', 'No staging?'], ['p', 'Straight to production.'], ['l', 'Brave.']],
      ['secret', ['m', 'Secret Santa time!'], ['l', 'Who did you get?'], ['m', 'That is a secret.'], ['p', 'Then rotate it.']]
    ] },
    { where: '', on: function () { return from(12, 25, 12, 28); }, chats: [   // Christmas, December 25-28
      ['rollback', ['p', 'Merry Christmas! Anything broken?'], ['m', 'Only the gravy.'], ['l', 'Rolling back to sandwiches.'], ['p', 'Best rollback ever.']],
      ['dessert alert', ['l', 'How much dessert is too much?'], ['m', 'I set an alert at six plates.'], ['l', 'And?'], ['p', 'It is firing.']]
    ] },
    { where: '', on: function () { return from(12, 29, 12, 31) || from(1, 1, 1, 5); }, chats: [   // New Year, December 29 - January 5
      ['release', ['m', 'New year, new me.'], ['p', 'Breaking changes?'], ['m', 'Minor fixes.'], ['l', 'Read the release notes.']],
      ['docs', ['l', 'My resolution: write more docs.'], ['p', 'Where is it written down?'], ['l', 'Good point.'], ['m', 'Strong start.']],
      ['clock', ['p', 'Happy New Year!'], ['m', 'Did the clocks survive?'], ['p', 'All but the oven.'], ['l', 'The oven is legacy.']]
    ] },
    { where: '', on: function () { return from(2, 14, 2, 14); }, chats: [   // Valentine's Day, February 14
      ['build', ['l', 'Roses are red.'], ['p', 'Violets are blue.'], ['m', 'The build is red too.'], ['l', 'I love you anyway.']]
    ] },
    { where: '', on: function () { return near(easter(), -2, 1); }, chats: [   // Easter, Good Friday to Easter Monday
      ['eggs', ['p', 'Easter egg hunt!'], ['m', 'In the garden?'], ['p', 'In the codebase.'], ['l', 'I found one from 2009.']],
      ['chocolate postmortem', ['l', 'Who ate all the chocolate?'], ['m', 'Blameless, please.'], ['p', 'A platypus ate it.'], ['l', 'Thank you for your honesty.']]
    ] },
    { where: 'uk', on: function () { return near(nth(5, 1, 1), -3, 0) || near(last(5, 1), -3, 0) || near(last(8, 1), -3, 0); }, chats: [   // UK bank holiday weekends in May and August
      ['weather', ['l', 'Bank holiday! What is the forecast?'], ['m', 'Rain.'], ['p', 'And later?'], ['m', 'Also rain, but with a day off.']],
      ['bbq', ['p', 'Three-day weekend!'], ['m', 'BBQ?'], ['l', 'Under an umbrella?'], ['p', 'We call it high availability.']]
    ] },
    { where: 'eu', on: function () { return from(4, 29, 4, 30) || from(5, 1, 5, 1); }, chats: [   // Europe, May 1 (from April 29)
      ['nap', ['m', 'Labour Day. We do not labour.'], ['l', 'Who made that rule?'], ['p', 'Somebody who needed a nap.'], ['m', 'A visionary.']]
    ] },
    { where: 'eu', on: function () { return from(8, 1, 8, 31); }, chats: [   // Europe, all of August
      ['office', ['p', 'Is anyone in the office?'], ['m', 'It is August in Europe.'], ['l', 'So, no?'], ['m', 'See you in September.']],
      ['office inbox', ['l', 'I emailed eleven people.'], ['p', 'Any replies?'], ['l', 'Eleven out-of-offices.'], ['m', 'A perfect response rate.']]
    ] },
    { where: 'uk eu us', on: function () { return from(7, 1, 8, 31); }, chats: [   // Summer holidays, July and August (UK, Europe, US)
      ['office', ['m', 'My out-of-office is on.'], ['l', 'So why are you answering?'], ['m', 'I am not here.'], ['p', 'Me neither. Nice weather.']],
      ['packing laptop', ['p', 'Packed for the beach: towel, hat, laptop.'], ['m', 'Leave one at home.'], ['p', 'Fine. No hat.'], ['l', 'That is not the one.']],
      ['handover docs', ['l', 'Who takes over while you are away?'], ['m', 'A very long document.'], ['p', 'And if it is wrong?'], ['m', 'I will send a postcard.']]
    ] },
    { where: 'us', on: function () { return from(7, 2, 7, 4); }, chats: [   // US, Fourth of July (July 2-4)
      ['bbq alert', ['m', 'Happy Fourth of July!'], ['l', 'Is that smoke on purpose?'], ['m', 'It is a cookout.'], ['p', 'Silencing the smoke alert.']],
      ['fireworks', ['p', 'Ready for the fireworks?'], ['l', 'In the sky, this time?'], ['p', 'Yes. Not in production.'], ['m', 'Happy Fourth!']]
    ] },
    { where: 'us', on: function () { return near(nth(9, 1, 1), -3, 0); }, chats: [   // US, Labor Day weekend
      ['roadtrip', ['l', 'Long weekend! Road trip?'], ['p', 'Who is driving?'], ['m', 'Not the platypus again.'], ['p', 'I know a golden path.']]
    ] },
    { where: '', on: function () { return from(10, 25, 10, 31); }, chats: [   // Halloween, October 25-31
      ['costume legacy', ['p', 'What is your Halloween costume?'], ['l', 'A legacy system.'], ['p', 'Scary!'], ['m', 'Nobody dares to touch it.']],
      ['ghost owner', ['m', 'I heard a noise in the server room.'], ['l', 'A ghost?'], ['m', 'A server nobody owns.'], ['p', 'Worse.']],
      ['candy access', ['l', 'Trick or treat?'], ['p', 'What is the trick?'], ['l', 'I have root access.'], ['m', 'Give the llama all the candy.']]
    ] },
    { where: 'uk', on: function () { return from(11, 5, 11, 5); }, chats: [   // UK, Bonfire Night (November 5)
      ['certificate', ['m', 'Remember, remember...'], ['l', 'To renew the certificate?'], ['m', 'The fifth of November.'], ['p', 'That is when it expired.']]
    ] },
    { where: 'us', on: function () { return near(nth(11, 4, 4), -3, 0); }, chats: [   // US, Thanksgiving week
      ['migration', ['m', 'Is the turkey ready?'], ['p', 'It is 90% done.'], ['l', 'It was 90% an hour ago.'], ['m', 'Like every migration.']],
      ['backup', ['l', 'What are you thankful for?'], ['m', 'Backups.'], ['p', 'Tested backups?'], ['m', 'Let us not ruin dinner.']]
    ] },
    { where: 'uk eu us', on: function () { return near(nth(11, 4, 4), 1, 4); }, chats: [   // Black Friday to Cyber Monday
      ['traffic', ['p', 'Black Friday traffic is here!'], ['m', 'We scaled for this.'], ['p', 'Enough?'], ['l', 'I bought three kettles. So far, so good.']],
      ['gpu', ['m', 'Did you buy anything on sale?'], ['l', 'A GPU, 40% off.'], ['p', 'What did it cost?'], ['l', 'Still all my money.']]
    ] }
  ];
  var zone = '';
  try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
  var REGION = /^Europe\/(London|Belfast)$/.test(zone) ? 'uk' : /^Europe\//.test(zone) ? 'eu' :
    /^(US\/|America\/(New_York|Detroit|Kentucky|Louisville|Indiana|Chicago|Menominee|North_Dakota|Denver|Boise|Phoenix|Los_Angeles|Anchorage|Juneau)|Pacific\/Honolulu)/.test(zone) ? 'us' : '';

  var B = BRANDS[tag.getAttribute('data-brand')];
  if (!B) return;

  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  var WA = '<svg viewBox="0 0 448 512" aria-hidden="true"><path fill="currentColor" d="M380.9 97.1C339 55.1 283.2 32 223.9 32c-122.4 0-222 99.6-222 222 0 39.1 10.2 77.3 29.6 111L0 480l117.7-30.9c32.4 17.7 68.9 27 106.1 27h.1c122.3 0 224.1-99.6 224.1-222 0-59.3-25.2-115-67.1-157zm-157 341.6c-33.2 0-65.7-8.9-94-25.7l-6.7-4-69.8 18.3L72 359.2l-4.4-7c-18.5-29.4-28.2-63.3-28.2-98.2 0-101.7 82.8-184.5 184.6-184.5 49.3 0 95.6 19.2 130.4 54.1 34.8 34.9 56.2 81.2 56.1 130.5 0 101.8-84.9 184.6-186.6 184.6zm101.2-138.2c-5.5-2.8-32.8-16.2-37.9-18-5.1-1.9-8.8-2.8-12.5 2.8-3.7 5.6-14.3 18-17.6 21.8-3.2 3.7-6.5 4.2-12 1.4-32.6-16.3-54-29.1-75.5-66-5.7-9.8 5.7-9.1 16.3-30.3 1.8-3.7.9-6.9-.5-9.7-1.4-2.8-12.5-30.1-17.1-41.2-4.5-10.8-9.1-9.3-12.5-9.5-3.2-.2-6.9-.2-10.6-.2-3.7 0-9.7 1.4-14.8 6.9-5.1 5.6-19.4 19-19.4 46.3 0 27.3 19.9 53.7 22.6 57.4 2.8 3.7 39.1 59.7 94.8 83.8 35.2 15.2 49 16.5 66.6 13.9 10.7-1.6 32.8-13.4 37.4-26.4 4.6-13 4.6-24.1 3.2-26.4-1.3-2.5-5-3.9-10.5-6.6z"/></svg>';

  var CSS = '\
:host{all:initial;position:fixed;right:20px;bottom:20px;z-index:1040;font-family:Roboto,system-ui,sans-serif;--c:' + B.color + '}\
*{box-sizing:border-box}\
button,a{font:inherit;-webkit-tap-highlight-color:transparent}\
:focus-visible{outline:3px solid #fff;outline-offset:2px;box-shadow:0 0 0 5px var(--c)}\
.go{position:relative;display:block;width:68px;height:68px;padding:0;border:0;border-radius:50%;background:#25d366;color:#fff;cursor:pointer;box-shadow:0 8px 24px rgba(10,16,30,.32);animation:in .6s cubic-bezier(.3,1.6,.5,1) both;transition:transform .25s cubic-bezier(.3,1.6,.5,1)}\
.go svg{display:block;width:42px;height:42px;margin:auto}\
.go{transform-origin:100% 100%}\
.go:hover{transform:scale(1.18)}\
.go.fly{background:none!important;box-shadow:none!important;outline:0!important;transform:none!important;transition:none!important}\
.go.gone{visibility:hidden}\
.panel{position:absolute;right:0;bottom:0;width:min(350px,calc(100vw - 24px));border-radius:22px;overflow:hidden;background:rgba(255,255,255,.8);-webkit-backdrop-filter:blur(24px) saturate(170%);backdrop-filter:blur(24px) saturate(170%);border:1px solid rgba(255,255,255,.75);transition:box-shadow .3s}\
.panel.on{box-shadow:0 18px 50px rgba(10,16,30,.35)}\
.cover{position:absolute;inset:0;background:#25d366;opacity:0;pointer-events:none}\
.panel:not(.on) .join svg{visibility:hidden}\
.panel[hidden]{display:none}\
.top{display:flex;align-items:center;gap:10px;padding:6px 8px 6px 18px;background:var(--c);color:#fff}\
.top b{display:block;font-size:18px;line-height:1.25;white-space:nowrap}\
.x{margin-left:auto;width:40px;height:40px;border:0;border-radius:50%;background:transparent;color:#fff;font-size:24px;line-height:1;cursor:pointer}\
.x:hover{background:rgba(255,255,255,.2)}\
.chat{height:min(320px,calc(100vh - 250px));min-height:120px;padding:12px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:8px;transition:opacity .35s}\
.chat.out{opacity:0}\
.row{display:flex;align-items:flex-end;gap:7px;transform-origin:0 100%;animation:pop .42s cubic-bezier(.3,1.7,.5,1) both}\
.row.me{flex-direction:row-reverse;transform-origin:100% 100%}\
.row img{width:38px;height:38px;border-radius:50%;flex:none;background:#fff}\
.say{max-width:250px;padding:7px 12px 8px;border-radius:16px 16px 16px 5px;background:#fff;color:#1d2733;font-size:14.5px;line-height:1.35;box-shadow:0 1px 3px rgba(10,16,30,.16);text-wrap:balance}\
.me .say{border-radius:16px 16px 5px 16px;background:var(--c);color:#fff}\
.me .dots u{background:currentColor}\
.say i{display:block;font-style:normal;font-size:12px;font-weight:700;color:#4c5a69}\
.dots{display:flex;gap:4px;padding:5px 1px}\
.dots u{width:7px;height:7px;border-radius:50%;background:#8593a1;animation:dot 1s infinite}\
.dots u:nth-child(2){animation-delay:.15s}.dots u:nth-child(3){animation-delay:.3s}\
.foot{padding:4px 12px 12px;text-align:center}\
.join{display:flex;align-items:center;justify-content:center;gap:9px;min-height:54px;border-radius:999px;background:#0f7d5c;color:#fff;font-size:17px;font-weight:700;text-decoration:none;white-space:nowrap;box-shadow:0 6px 18px rgba(15,125,92,.4);transition:transform .2s,background .2s}\
.join:hover{transform:translateY(-2px);background:#0c6a4e}\
.join svg{width:22px;height:22px}\
.note{margin:9px 0 0;font-size:11.5px;line-height:1.35;color:#3d4a58;white-space:nowrap}\
.note a{color:inherit;font-weight:700;text-decoration:none}\
@keyframes in{from{transform:scale(0) rotate(-40deg)}}\
@keyframes pop{from{opacity:0;transform:scale(.5) translateY(14px)}}\
@keyframes dot{0%,60%,100%{transform:none;opacity:.5}30%{transform:translateY(-5px);opacity:1}}\
@media (max-width:575px){:host{right:12px;bottom:12px}.go{width:60px;height:60px}.go svg{width:37px;height:37px}}\
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}\
@media (max-width:359px){.note{white-space:normal}.join{font-size:16px}}\
@media print{:host{display:none}}';

  function el(name, cls, text) {
    var e = document.createElement(name);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function any(a) { return a[Math.floor(Math.random() * a.length)]; }

  /* which chat comes next. The first word(s) of a chat are its topics: a topic does not return within five chats, and no
     chat comes back within twelve. Kept for the visit (sessionStorage), so a new page does not start over. */
  var KEY = 'wa-chats', told = { seen: [], topics: [], special: false, mine: true };
  try { told = JSON.parse(sessionStorage.getItem(KEY)) || told; } catch (e) {}
  function pick() {
    now = new Date(); now.setHours(0, 0, 0, 0);
    function fresh(list) { return list.filter(function (c) { return told.seen.indexOf(c[1][1]) < 0; }); }
    function apart(list) {
      return list.filter(function (c) { return !c[0].split(' ').some(function (w) { return told.topics.join(' ').split(' ').indexOf(w) >= 0; }); });
    }
    function others(list) {                        // the site's own animal never opens two chats in a row, nor the first one
      var o = told.mine ? list.filter(function (c) { return c[1][0] !== B.me; }) : list; return o.length ? o : list;
    }
    var today = [];
    CALENDAR.forEach(function (s) { if ((!s.where || s.where.split(' ').indexOf(REGION) >= 0) && s.on()) today = today.concat(s.chats); });
    var usual = fresh(B.chats), special = apart(fresh(today)).filter(function (c) { return !told.mine || c[1][0] !== B.me; });
    if (!apart(usual).length) { told.seen = told.seen.slice(-12); usual = fresh(B.chats); }   // a new round
    var pickToday = special.length && !told.special && Math.random() < .8;
    var c = any(others(pickToday ? special : apart(usual).length ? apart(usual) : usual));
    told.special = !!pickToday; told.mine = c[1][0] === B.me;
    told.seen.push(c[1][1]); told.topics = told.topics.concat(c[0]).slice(-5);
    try { sessionStorage.setItem(KEY, JSON.stringify(told)); } catch (e) {}
    return c.slice(1);
  }
  var brand = tag.getAttribute('data-brand');
  function pic(cls, file) { var f = el('img', cls); f.alt = ''; f.src = IMG + file + V; return f; }

  function start() {
    var host = el('div'); host.id = 'wa-community';
    var root = host.attachShadow({ mode: 'open' });
    var css = el('style'); css.textContent = CSS; root.appendChild(css);

    var panel = el('section', 'panel'); panel.hidden = true; panel.id = 'p';
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'WhatsApp community');
    var top = el('div', 'top'), title = el('div'), x = el('button', 'x', '×');
    title.appendChild(el('b', '', ({ sreday: 'SREday', llmday: 'LLMday', platformday: 'PLATFORMday' })[brand]));
    x.type = 'button'; x.setAttribute('aria-label', 'Close');
    top.appendChild(title); top.appendChild(x);
    var chat = el('div', 'chat'); chat.setAttribute('aria-hidden', 'true');
    var foot = el('div', 'foot'), join = el('a', 'join');
    join.href = JOIN; join.target = '_blank'; join.rel = 'noopener';
    join.innerHTML = WA; join.appendChild(el('span', '', 'Join WhatsApp Community'));
    var note = el('p', 'note', 'Members and the organiser can see your number. '), tc = el('a', '', 'T&C');
    tc.href = '/assets/tnc.pdf'; tc.target = '_blank'; note.appendChild(tc);
    foot.appendChild(join); foot.appendChild(note);
    panel.appendChild(top); panel.appendChild(chat); panel.appendChild(foot);
    var cover = el('div', 'cover'); panel.appendChild(cover);

    var go = el('button', 'go');
    go.type = 'button'; go.setAttribute('aria-label', 'WhatsApp community');
    go.setAttribute('aria-expanded', 'false'); go.setAttribute('aria-controls', 'p');
    go.innerHTML = WA;
    root.appendChild(panel); root.appendChild(go);
    document.body.appendChild(host);

    var timer = 0, isOpen = false;
    function later(fn, ms) { clearTimeout(timer); timer = setTimeout(fn, ms); }
    function bubble(who, text) {
      var row = el('div', 'row' + (who === B.me ? ' me' : '')), head = pic('', WHO[who].toLowerCase() + '.png'), say = el('div', 'say');
      if (who !== B.me) say.appendChild(el('i', '', WHO[who]));
      if (text) say.appendChild(document.createTextNode(text));
      else { var d = el('span', 'dots'); d.innerHTML = '<u></u><u></u><u></u>'; say.appendChild(d); }
      row.appendChild(head); row.appendChild(say); chat.appendChild(row);
      return row;
    }
    function next() {
      var lines = pick(), i = 0;
      chat.textContent = ''; chat.classList.remove('out');
      if (still) { lines.forEach(function (l) { bubble(l[0], l[1]); }); later(next, 9000); return; }
      (function line() {
        if (i === lines.length) {
          later(function () { chat.classList.add('out'); later(next, 400); }, 3800);
          return;
        }
        var l = lines[i++], typing = bubble(l[0]);
        later(function () {
          chat.removeChild(typing); bubble(l[0], l[1]);
          later(line, 650 + l[1].length * 22);     // time to read it
        }, 550 + l[1].length * 14);
      })();
    }

    /* the button becomes the chat: the green circle in the corner opens into the panel while its icon flies to the icon of
       the Join button; closing plays the same film backwards, also half way through */
    var moves = [];
    function settle() {
      moves.forEach(function (m) { m.onfinish = null; m.cancel(); }); moves = [];
      panel.hidden = !isOpen; panel.classList.toggle('on', isOpen);
      go.classList.remove('fly'); go.classList.toggle('gone', isOpen);
    }
    function merge() {
      if (still || !panel.animate) { settle(); return; }
      if (moves.length) { moves.forEach(function (m) { m.reverse(); }); return; }
      var icon = go.querySelector('svg'), was = icon.getBoundingClientRect(), size = go.getBoundingClientRect().width;
      go.classList.remove('gone'); go.classList.add('fly');
      panel.hidden = false; panel.classList.remove('on');
      var base = icon.getBoundingClientRect(), goal = join.querySelector('svg').getBoundingClientRect();
      if (!isOpen) { was = base; size = go.offsetWidth; }
      function at(b) {
        return 'translate(' + (b.left + b.width / 2 - base.left - base.width / 2) + 'px,' + (b.top + b.height / 2 - base.top - base.height / 2) + 'px) scale(' + b.width / base.width + ')';
      }
      var how = { duration: isOpen ? 520 : 380, easing: 'cubic-bezier(.5,0,.15,1)', direction: isOpen ? 'normal' : 'reverse', fill: 'both' };
      moves = [
        panel.animate([
          { clipPath: 'inset(' + (panel.offsetHeight - size) + 'px 0px 0px ' + (panel.offsetWidth - size) + 'px round ' + size / 2 + 'px)' },
          { clipPath: 'inset(0px 0px 0px 0px round 22px)' }], how),
        cover.animate([{ opacity: 1 }, { opacity: 1, offset: .25 }, { opacity: 0, offset: .85 }, { opacity: 0 }], how),
        icon.animate([{ transform: at(was) }, { transform: at(goal) }], how),
        join.querySelector('span').animate([{ opacity: 0 }, { opacity: 0, offset: .88 }, { opacity: 1 }], how)   // the label waits for the icon
      ];
      moves[0].onfinish = settle;
    }
    function open(yes) {
      if (yes === isOpen) return;
      isOpen = yes; go.setAttribute('aria-expanded', String(yes));
      merge(); clearTimeout(timer);
      if (yes) { chat.textContent = ''; later(next, still ? 0 : 380); x.focus({ preventScroll: true }); }
      else go.focus({ preventScroll: true });
    }
    go.addEventListener('click', function () { open(!isOpen); });
    x.addEventListener('click', function () { open(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') open(false); });
    document.addEventListener('pointerdown', function (e) { if (isOpen && e.composedPath().indexOf(host) < 0) open(false); });
    document.addEventListener('visibilitychange', function () {   // nothing runs in a hidden tab
      if (!isOpen) return;
      if (document.hidden) clearTimeout(timer); else next();
    });
  }

  function idle() { (window.requestIdleCallback || setTimeout)(start, { timeout: 2000 }); }
  if (document.readyState === 'complete') idle(); else window.addEventListener('load', idle);
})();
