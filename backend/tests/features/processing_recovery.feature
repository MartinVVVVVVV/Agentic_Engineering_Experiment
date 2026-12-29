@AE-21
Feature: Investigate and safely recover exceptions

  @AE-21-01
  Scenario: Connect the safe technical result to scoped recovery evidence
    Given an identified quote operation encounters a technical failure
    When an explicitly granted operator examines the owned workspace
    Then the safe failure and case share a correlation identifier
    And the case reveals no quote inputs

  @AE-21-02
  Scenario: Retry the same recoverable case once
    Given the case records a transient outage and the context still matches
    When the operator requests that retry twice
    Then both requests refer to the same durable attempt and at most one new revision

  @AE-21-03
  Scenario: Reject replay after the confirmed context changes
    Given newly confirmed facts replaced the original workspace context
    When the operator attempts the old retry
    Then the case requires a new evaluation and older results are preserved

  @AE-21-04
  Scenario: Keep the technical outcome if evidence storage fails
    Given the dependency and the exception store are unavailable
    When an identified operation fails
    Then safe telemetry uses the original correlation and makes no durable claim
