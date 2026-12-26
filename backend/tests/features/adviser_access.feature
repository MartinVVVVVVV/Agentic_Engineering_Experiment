@AE-24
Feature: Adviser access fails closed

  @AE-24-01
  Scenario: Reject a request without an authenticated session
    When an anonymous caller requests the current adviser session
    Then the API denies access without returning adviser data

  @AE-24-02
  Scenario: Fail closed when the identity provider is not configured
    Given the adviser identity provider is not configured
    When a caller tries to start adviser sign-in
    Then adviser sign-in is unavailable and the API sends no redirect
