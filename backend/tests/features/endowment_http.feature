@AE-19
Feature: Retrieve a synthetic Endowment fixture over HTTP

  @AE-19-01
  Scenario: Return the approved fixed quote fixture
    When the workload sends the approved complete fixture
    Then the quote contains the approved source values and no invented fee

  @AE-19-02
  Scenario: Return explicit unpriced outcomes
    When the workload sends missing, invalid and unsupported fixture inputs
    Then the results are distinct and contain no quote

  @AE-19-03
  Scenario: Exercise configured dependency faults
    When the workload calls each configured fault service
    Then timeout, malformed payload and service failure can be observed over HTTP
