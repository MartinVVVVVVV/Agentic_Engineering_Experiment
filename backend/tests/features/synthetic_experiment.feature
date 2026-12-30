@AE-23
Feature: Verify the full synthetic experiment

  @AE-23-01
  Scenario: Verify the complete authorised journey
    Given the approved synthetic dataset contains customer and prospect cases
    When a reviewer runs the representative local E2E journeys
    Then life questions, quote, revision, preference and mock Endowment are evidenced, including authorised resume

  @AE-23-02
  Scenario: Verify accessibility and fault isolation
    Given a keyboard-only journey and controlled recovery cases are available
    When a reviewer checks the representative flows
    Then controls, focus and status are perceivable, cross-scope access is denied and injected faults preserve successful history

  @AE-23-03
  Scenario: Measure the accepted workload
    Given the environment, concurrency, fixtures and thresholds have been approved
    When the benchmark runs at the pinned revision
    Then the report identifies pass or fail for each agreed threshold and separates upstream and human input time
