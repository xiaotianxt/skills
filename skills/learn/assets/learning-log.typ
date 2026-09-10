// Text is data, never eval'd as Typst markup.
#let learning-log(mode) = {
  let events = json("events.json")
  heading(level: 1, [Learning events — #mode])
  if events.len() == 0 {
    [No new events. See the preserved legacy baseline below.]
  }
  for event in events {
    let errors = event.at("errors", default: ())
    if mode == "task" or errors.len() > 0 {
      heading(level: 2, event.id + " · " + event.date + " · " + event.unit)
      for key in ("session", "source", "status", "question", "answer", "score", "feedback", "evidence", "supersedes", "next") {
        if key in event {
          block[#strong(key + ": ")#text(event.at(key))]
        }
      }
      if mode == "error" {
        for error in errors {
          heading(level: 3, error.id + " · " + error.status)
          for key in ("category", "correction", "action", "evidence") {
            if key in error {
              block[#strong(key + ": ")#text(error.at(key))]
            }
          }
        }
      }
    }
  }
}
