Model: mira (Muse Wonder)
Genre: technical-docs
Topic: setting up a CI/CD pipeline
Prompt: Write technical documentation about setting up a CI/CD pipeline

# Setting Up a CI/CD Pipeline

Continuous Integration (CI) and Continuous Delivery (CD) automate the process of building, testing, and deploying your software. A well-designed pipeline catches defects early, reduces manual release work, and makes deployments routine instead of risky. This guide describes the essential components and the steps to set up a pipeline using a typical YAML-based CI service.

## Pipeline stages

Most pipelines consist of the following stages, executed in order:

1. **Build** — compile the code and produce artifacts.
2. **Test** — run unit tests, integration tests, and linters.
3. **Package** — build a deployable unit, such as a Docker image.
4. **Deploy to staging** — release the artifact to an environment that mirrors production.
5. **Deploy to production** — release after automated checks or manual approval.

If any stage fails, the pipeline stops and notifies the team, preventing broken code from progressing further.

## Example configuration

```yaml
stages:
  - build
  - test
  - deploy

build-job:
  stage: build
  script:
    - npm ci
    - npm run build

test-job:
  stage: test
  script:
    - npm run test

deploy-job:
  stage: deploy
  script:
    - ./deploy.sh
  only:
    - main
```

## Best practices

- **Keep the pipeline fast.** A pipeline that takes an hour will be avoided; aim for under ten minutes for the core feedback loop, and run slow test suites in parallel or on a schedule.
- **Make builds reproducible.** Pin dependency versions and build inside containers so that "works on my machine" problems disappear.
- **Store secrets securely.** Use the CI system's secret management, never plain text in the repository.
- **Treat the pipeline configuration as code.** Review changes to it with the same care as application changes.
- **Deploy small and often.** Frequent, small releases are safer and easier to roll back than large, infrequent ones.
