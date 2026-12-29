export type EndowmentInputs = {
  monthly_contribution: string;
  term_years: number;
};

export type EndowmentOutcome =
  | {
      status: "QUOTED";
      quote: EndowmentInputs & {
        source_quote_id: string;
        currency: "ZAR";
        illustration: string;
        valid_until_exclusive: string;
        conditions: string[];
      };
    }
  | {
      status: "INFORMATION_REQUIRED";
      questions: { id: string; label: string; type: "integer" | "decimal" }[];
    }
  | { status: "TECHNICAL_ERROR"; correlation?: string }
  | {
      status:
        | "UNAVAILABLE"
        | "INVALID_REQUEST"
        | "CONTEXT_CHANGED"
        | "SESSION_UNAVAILABLE";
    };
