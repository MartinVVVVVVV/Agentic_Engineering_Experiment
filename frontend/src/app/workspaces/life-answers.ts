export type LifeAnswer = string | number;
export type LifeFacts = Record<string, LifeAnswer>;

export type LifeQuestion = {
  id: string;
  label: string;
  required: boolean;
  validation: {
    type: "integer" | "string";
    enum?: LifeAnswer[];
    minimum?: number;
    maximum?: number;
    multipleOf?: number;
    currency?: string;
  };
};

export function collectLifeAnswers(
  questions: LifeQuestion[],
  form: FormData,
  facts: LifeFacts,
  revalidate = false,
): { facts: LifeFacts } | { error: string } {
  const next = { ...facts };
  for (const { id, label, required, validation } of questions) {
    const raw = form.get(id);
    if (raw === "" && !required) {
      delete next[id];
      continue;
    }
    if (typeof raw !== "string" || raw.trim() === "")
      return { error: `Enter an answer for ${label}.` };
    const answer = validation.type === "integer" ? Number(raw) : raw;
    const invalidNumber =
      typeof answer === "number" &&
      (!Number.isSafeInteger(answer) ||
        (validation.minimum !== undefined && answer < validation.minimum) ||
        (validation.maximum !== undefined && answer > validation.maximum) ||
        (validation.multipleOf !== undefined &&
          answer % validation.multipleOf !== 0));
    if (invalidNumber || (validation.enum && !validation.enum.includes(answer)))
      return { error: `Check the requested value for ${label}.` };
    Object.defineProperty(next, id, {
      value: answer,
      enumerable: true,
      configurable: true,
      writable: true,
    });
  }
  if (
    !revalidate &&
    Object.keys(next).length === Object.keys(facts).length &&
    Object.entries(next).every(
      ([id, answer]) => Object.hasOwn(facts, id) && facts[id] === answer,
    )
  )
    return {
      error: "Change an answer requested by the quote before submitting again.",
    };
  return { facts: next };
}
