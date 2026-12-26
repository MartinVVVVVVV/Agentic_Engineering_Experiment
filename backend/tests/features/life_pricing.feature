@AE-13
Feature: Price and reproduce a synthetic life quote

  @AE-13-01
  Scenario: Match independently reviewed expected cents
    When the life engine evaluates the approved premium fixtures
    Then all seven premiums match the expected exact ZAR cents

  @AE-13-02
  Scenario: Reproduce a result using its pinned context
    When the same life case is evaluated under different ambient decimal contexts
    Then the price and protected replay provenance are identical

  @AE-13-03
  Scenario: Return no premium for non-priced outcomes
    When the life engine evaluates non-priced cases
    Then it returns the respective outcome without a premium

  @AE-13-04
  Scenario: Respect the price and validity boundaries
    When the life engine evaluates the minimum premium case at the release boundary
    Then the premium uses the floor and expires at the exclusive release end
