# API gateway
Front door for all public and partner API traffic.

- aka = the gateway
- aka = gw
- language: Go
- customer_facing: yes
- owned_by -> [[teams/platform]]
- depends_on -> [[datastores/redis-cache]]
- depends_on -> [[services/auth-service]]

- depends_on <- [[services/driver-app-backend]]
- depends_on <- [[services/customer-portal]]
- depends_on <- [[services/admin-console]]
- uses <- [[customers/okapi-pharma]]
- uses <- [[customers/halyard-marine]]

## Notes

Rate limit is 600 requests per minute per API key. Its config lives in the platform-config repo.
