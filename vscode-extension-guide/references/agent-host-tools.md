# Extension Tools in Agent Host Sessions

Tools registered with `vscode.lm.registerTool` reach VS Code Chat only. A session the extension starts through the Agent Host (a client of the Agent Host Protocol, AHP) has no `tool_search_tool` and does not list them. To let such a session call extension code, register **client tools** on that session. Verified against a live host (protocol 1.2) with the Copilot agent.

## Mechanism

1. Open the session and subscribe to its session channel.
2. Dispatch `session/activeClientSet` on the session channel with `activeClient: { clientId, displayName, tools: [{ name, description, inputSchema }] }`. `clientId` must equal the one sent in `initialize`.
3. The model calls the tool. The host adds a `session/inputNeededSet` action whose `request` has `kind: "toolClientExecution"`, `chat`, `turnId`, `clientId` and a running `toolCall` (`toolCallId`, `toolName`, `toolInput` as a JSON string). It appears only after the confirmation gate, so auto-approve is not required.
4. Run the tool and dispatch `chat/toolCallComplete` on the **chat** channel: `{ turnId, toolCallId, result: { success, pastTenseMessage, content: [{ type: "text", text }] } }`.
5. Withdraw with `session/activeClientRemoved` when the run ends. The host also drops a disconnected client.

The connection must stay open for the whole turn, so a fire-and-forget send (queueing into an existing chat, then closing) cannot carry client tools.

## Invariants

- Registration is confirmed by re-subscribing and finding every tool in `activeClients`, not by the RPC reply, and by no rejected echo of the action. Send nothing until confirmed; if unconfirmed, withdraw the tools and run without them (best-effort) instead of dispatching with a half-registered set.
- Serve only requests with your `clientId`, the run's chat and its turn (hold a call that arrives before the turn id is known). Answer every other call with a failed completion so the host does not wait for it. Registration is session-wide, not chat-wide.
- Honor `session/inputNeededRemoved` for calls still waiting; run calls one at a time; abort running work and withdraw at the end.
- A completion that cannot be delivered leaves the host waiting forever: retry once, then cancel the turn.
- Gate the feature per task (settable only from the user's own editor, not from the tools it grants; default-on only in the create form is acceptable once the grant is narrow), keep the granted tools narrower than the Chat versions (cap, one level of nesting, read-only where possible, no write path that can grant the flag), and treat the tools as best-effort: on a route or host that cannot carry them (Chat route, CLI, existing chat, registration failure) run the task without them and log why, rather than failing the scheduled run. Keep the existing write gates (settings, workspace trust) inside the tool.

## Verify

Test with a fake host that records dispatches: registration before the message, own-turn call answered, foreign turn/chat refused, unconfirmed registration sends nothing, undeliverable result cancels the turn. Then run the real client once against a live host with a harmless tool and read the model's answer.
