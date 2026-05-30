# Prompts — session 0009

Verbatim user prompts for this session. Paired with
[`../0009-naive-heuristic-agents.md`](../0009-naive-heuristic-agents.md).

---

**1.**
> Ok, I think the project is ready for Phase 3. I would like to develope a naive AI for both mrx and the detectives. The first things I would think to implement if I was tasked to do it without looking anything up.
> For the detectives I would probably design it as: The possible mrx positions are devided amonst the 3 detectives. Each of them tries to go near the positions alloted to him. Best would be if this devision is based on proximity, so that the positions to cover for an agent are near him. This does not take into account possible future moves of mrx and what tickets one would like to give mrx. But these are hard to quantify even for humans. Another possibility would be a kind of breath first search where the detectives simulate themselves multiple moves of mrx and themselves. This involves a models of mrx in the deteve AI.
> For mrx it is easier. Probably just maximizing the distance between detectives and mrx is already a very good heuristic. The breath first probably also a very effective strategy.
> Next I want to talk about each of these algorithms until I feel like we are on the same page about them.

**2.** *(answers to the design question rounds)*
> Build order = Heuristics first · Detective targeting = Move toward centroid · Mr. X policy = Min-distance + save specials · Mr. X specials = Emergency only · Detective tickets = Prefer plentiful
