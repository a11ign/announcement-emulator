# A11-870: the runtime's collector takes a post before it answers it

`do_POST` in `middleware/runtime/main.py` answered a post and only then put it in the inbox. Each post has a thread of its own, so the sender's next post could be taken first. Told out of order, `misses/devtools-frames` and `misses/devtools-frames-scrolled-to` give the differences `runtime-nvda` showed.

The command runs one test of `test_main.py`. `PostsInOrder` tells both recordings to a real collector whose inbox is slow to take the post CI showed was overtaken; it fails on the base for both. It needs no NVDA; the rest of the module does, and `runtime-nvda` runs it.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_main.py' -k PostsInOrder
```
