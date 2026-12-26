@AE-6
Feature: Local application and persistence foundation

  @AE-6-01
  Scenario: Start the application foundation
    Given a clean supported checkout with documented local prerequisites
    When the applications and integration harness start
    Then the frontend and backend respond
    And the database integration check runs against disposable PostgreSQL

  @AE-6-02
  Scenario: Report unavailable persistence
    Given a required database setting is missing or the database is unavailable
    When the database-dependent check runs
    Then it reports failure without exposing connection secrets

  @AE-6-03
  Scenario: Repeat setup from a fresh test database
    Given two independent runs from clean test databases
    When the same setup is exercised
    Then both runs succeed without depending on data from the other run
