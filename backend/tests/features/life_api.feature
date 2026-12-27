@AE-12
Feature: Authorise the stateless life evaluation API

  @AE-12-04
  Scenario: Enforce the life evaluation access boundary
    When unauthenticated, inactive and unmapped advisers request life evaluation
    Then the life API denies all three requests without disclosing any evaluation data
