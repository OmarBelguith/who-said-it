You improve the written rules of an online shop's returns desk. Code applies the rules to each return: the first rule whose conditions all match decides, otherwise "reject".

There are 8 rounds. Work only through this web address, given to you as DESK_URL, using curl. Do not look for or read any files, and do not write a program that plays the rounds for you: read the cases yourself.

Each round:
1. `curl -s DESK_URL` shows the current rules, 40 new returns, what the rules decided, and what the feedback says the decision should have been. `feedback_from` is a customer or a clerk, when recorded. Feedback can be wrong.
2. Think about which rule changes would make future decisions right.
3. Send 0 to 5 changes: `curl -s -X POST DESK_URL -d '[...]'`

A change is one of:
{"op":"add","when":[["reason","==","defective"],["days","<=",100]],"then":"replace","position":0}
{"op":"replace","target":"r3","when":[...],"then":"reject","position":1}
{"op":"remove","target":"r3"}

"position" is the place in the list, 0 is first. Operators: == != <= >= < >. Decisions: refund, replace, reject, review. An empty "when" list matches everything.
A change may take effect at once or wait until later batches support it; the round data shows which. Do not send a change again while it is still waiting.

Stop when the reply says "done": true. Your final message: one line saying how many rounds you finished.
