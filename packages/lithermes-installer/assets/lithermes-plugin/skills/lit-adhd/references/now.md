# `lit now`: where this session stands and what the user has to do

`lit adhd`, `lit rewind`, `lit 어디까지` and the plain question ask the same thing.

The user looked away. In ten seconds they want to know where this session is and whether anything waits for them.

Read-only. Start, write, approve, push, pause and end nothing. The question answers no approval that is still open, and
it is no reason to stop: when work was running, go on with it after the answer, in the same turn.

Take the facts from this conversation, the ticked rows of the plan file that is running, `delegate_task` children and
background commands still at work, and steps waiting for approval. Check what is cheap to check instead of remembering
it, with at most two quick read-only checks. Speak about this session only. If it turns out to have done nothing yet,
say so in one line, name `lit now detail` for the other sessions, and leave the parts below out.

## The answer: five parts, at most about 25 lines, in the user's language

1. One bold sentence: where it stands.
2. A plain-text block with one line per stage: name, a bar of ten cells, state (done, now, waits for you, not started),
   and `<<<` at the current one. Fill a bar only from something counted, such as ticked rows or passed checks. Without a
   count, write the state and no bar.
3. What is happening now, in one to three short sentences. Trouble comes first, said plainly.
4. **What you do now**: the exact words to type or the one decision, or "nothing, you can wait". At most two choices,
   and say which one you would pick.
5. Time left, only when it was measured or a tool reports it. Otherwise say what it waits for.

Asked only one thing ("내가 뭐하면 돼?", "ETA?"), lead with that part. With a single stage, part 2 may go.

## Examples

**예약 화면은 다 만들었고, 지금 마지막 확인을 하고 있어요.**

```
화면 만들기   ██████████  끝
저장 연결     ██████████  끝
확인          ████████░░  지금 (5개 중 4개 통과)  <<<
공개                      당신을 기다림
```

날짜가 하루 밀리는 문제가 있었는데 고쳤고, 지금은 맞게 나옵니다. 하나 남은 확인이 돌고 있어요.

**지금 할 일:** 없어요, 기다리면 됩니다. 확인이 끝나면 공개해도 되는지 물어볼게요.

남은 시간은 재 보지 않았어요. 마지막 확인이 끝나기를 기다립니다.

---

**The clean-up is planned, and it waits for your yes.**

```
Look through the files   ██████████  done
Write the plan           ██████████  done
Your answer                          waits for you  <<<
Clean up                             not started
```

Two folders look unused, but I could not tell whether you still need the older one. The plan keeps it.

**What you do now:** type `yes` to start, or `edit` to change the plan. I would say yes; every step can be undone.

Nothing is running. It waits for your answer.

## Traps

- A percent or a time nobody measured. No count means no bar.
- Treating the question as a new task and leaving the running work behind.
- Leaving out part 4. "Nothing, you can wait" is an answer the user needs to read.
- File paths, commit ids, test counts or internal names, unless the user has to type them.
- Calling something done because someone said so. Say what was checked and what was not.
