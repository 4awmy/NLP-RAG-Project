# Human-in-the-loop pause and resume

The graph pauses at a clarification, solution-gate, or review interrupt. The
caller uses the same thread ID to inspect the pending payload and resume; a
SQLite-backed graph can be rebuilt after a process restart.

```mermaid
sequenceDiagram
    actor Student
    participant Client as API or caller
    participant Graph
    participant Saver as Checkpointer
    participant Node as Interrupt node

    Student->>Client: Submit question
    Client->>Graph: invoke(input, graph_config(thread_id))
    Graph->>Node: Run until interrupt(payload)
    Node->>Saver: Save state and pending interrupt
    Saver-->>Graph: Checkpoint saved
    Graph-->>Client: Paused with interrupt payload
    Client->>Saver: get_pending(thread_id)
    Saver-->>Client: Pending payload
    Note over Client,Saver: On restart, build a new graph with the same SQLite checkpoint.
    Client->>Graph: invoke(Command(resume=value), same thread_id)
    Graph->>Saver: Restore checkpoint for thread_id
    Saver-->>Graph: Paused state and resume point
    Graph->>Node: Resume with submitted value
    Node-->>Graph: Return state update and trace
    Graph->>Saver: Save resumed state
    Graph-->>Client: Continue to completion or next pause
    Client-->>Student: Deliver answer or next question
```

The resume value depends on the pause: clarification supplies `clarification`,
the solution gate supplies `choice`, and review supplies `action` plus any
associated feedback or edit. A finished thread has no pending interrupt.
