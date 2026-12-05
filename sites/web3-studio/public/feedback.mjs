export function createFeedbackIdStore(newId = () => crypto.randomUUID()) {
  let pendingId = null;
  let pendingKey = null;
  return {
    idFor(fields) {
      const key = JSON.stringify([fields.frequency, fields.usefulness, fields.interest, Boolean(fields.ownCompleted)]);
      if (!pendingId || pendingKey !== key) {
        pendingId = newId();
        pendingKey = key;
      }
      return pendingId;
    },
    clear() {
      pendingId = null;
      pendingKey = null;
    },
  };
}
