export function nextPageScroll({ scrollTop, clientHeight, scrollHeight, lineHeight }) {
  const maxScroll = Math.max(0, scrollHeight - clientHeight);
  const page = Math.max(1, clientHeight - Math.max(0, lineHeight) * 2);
  return Math.min(maxScroll, scrollTop + page);
}

export function createCommandHistory() {
  let commands = [];
  let cursor = 0;
  let draft = "";

  return {
    clear() {
      commands = [];
      cursor = 0;
      draft = "";
    },

    record(command) {
      commands.push(command);
      cursor = commands.length;
      draft = "";
    },

    navigate(direction, currentValue) {
      if (!commands.length || ![-1, 1].includes(direction)) {
        return currentValue;
      }

      if (direction < 0) {
        if (cursor === commands.length) {
          draft = currentValue;
        }
        cursor = Math.max(0, cursor - 1);
        return commands[cursor];
      }

      if (cursor < commands.length) {
        cursor += 1;
      }
      return cursor === commands.length ? draft : commands[cursor];
    },
  };
}
