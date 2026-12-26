@AE-12
Feature: Evaluate synthetic life eligibility and request information

  @AE-12-01
  Scenario: Return actionable questions and advance after an answer
    When the engine evaluates life facts before and after a valid tobacco answer
    Then it advances from the risk question to the disclosure questions

  @AE-12-02
  Scenario: Apply the approved referral precedence
    When the engine evaluates complete core facts with a known referral
    Then it returns the referral reason without asking for remaining disclosures

  @AE-12-03
  Scenario: Distinguish invalid, unsupported and failed evaluation
    When the engine checks invalid input, an unsupported term and an expired release
    Then it returns distinct invalid, unavailable and technical outcomes
