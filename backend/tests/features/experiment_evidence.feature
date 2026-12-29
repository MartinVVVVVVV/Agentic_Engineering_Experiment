@AE-22
Feature: Audit consequential actions and measure friction

  @AE-22-01
  Scenario: Audit a consequential authorised action
    Given an adviser or operator completes an audited action
    When an authorised reviewer investigates it
    Then a protected event identifies the actor, action, scope, time and safe reference

  @AE-22-02
  Scenario: Keep sensitive facts out of diagnostics
    Given a synthetic evaluation includes risk answers
    When the workflow emits logs and metrics
    Then diagnostic telemetry preserves safe codes and timings without risk values, credentials or raw identifiers

  @AE-22-03
  Scenario: Distinguish experiment outcomes and effort
    Given the dataset contains a completed quote, a referral, a failure and an abandonment under the agreed rule
    When an authorised reviewer queries the measures
    Then those outcomes are reported separately and support touches and minutes are captured separately
