# AI coding tools compared on the same task

Draft article for review, written 21 December 2026, and nothing
is published. This is topic 1 from the shortlist in
`workshop-lessons-to-articles-2026-12-19.md`, and the source
material is the workshop landing page on AI Shipping Labs plus
the shortlist.

If you want to compare AI coding tools, give them the same task.
Every vendor demo uses a task that makes the tool look good. The
same task for all of them makes the differences visible: what
each tool produces, and how much work stays with you.

In my workshop "AI Coding Tools Compared" we build the same small
app with every tool: Snake in React. We don't try to ship a
polished game. We compare the tools on identical input.

## Four groups of tools

The walkthrough starts with chat applications. Then it goes to
coding assistants and IDEs, then to project bootstrappers, and
agents come last.

A chat application, ChatGPT, gives you code in a message. You copy
it into your project yourself. In the workshop, the ChatGPT version
of Snake keeps the whole game in one React component. That's what
a chat app produces from a short prompt, a working first version
in one file. You decide the project structure yourself.

Copilot and Cursor work inside your editor, on your existing
project. You write the code. The tool helps you as you go. It
gives you completions and edits, and it answers questions about
the code that's already there.

With a project bootstrapper like Lovable, you describe the app
and you get a hosted preview of it. On the workshop page you can
open the Lovable version of Snake and play it. You don't set up
the project yourself, and you don't see the setup work at all.

An agent, Claude Code, works inside the project. The agent
version of Snake splits the page shell and the game into separate
components.

It adds a score, a start and restart flow, WASD controls, and a
choice between walls that end the game and walls you pass
through. One prompt in a chat gives you one file. The agent gives
you a small project with structure.

- ChatGPT, a chat application. You send a prompt and copy the
  code into your project.
- Copilot, a coding assistant. It helps you inside your editor
  while you write the code.
- Cursor, an AI editor. It edits your project from inside the
  editor.
- Lovable, a project bootstrapper. It builds the app from a
  description and gives you a preview.
- Claude Code, an agent. It works in the project and changes
  several files.

## The stopping points

The Snake results show where each group stops. The chat stops at
code in a message, and you do the integration. The bootstrapper
stops at a preview, and the setup stays hidden. The assistant
stays inside your editor and helps with the code you write. The
agent keeps working in the project across files and adds features
on top of the first version.

So the choice isn't about which tool is best in general. The
choice is about how you want to work.

- If you want a quick first version of one file, a chat is
  enough.
- If you want help while you write the code yourself, take an
  assistant in your editor.
- If you want to see an app before you build it, take a
  bootstrapper.
- If you want the tool to do a multi-step task inside a real
  project, take an agent.

## Run the comparison yourself

In the 10 lessons we run all of these tools on the Snake task,
and you get the code of each version. We run a workshop on this
comparison.

Sign up here: https://prod.aishippinglabs.com/workshops/ai-coding-tools-compared
