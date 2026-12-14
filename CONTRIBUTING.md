# Contributing

Welcome to the Emulate Edge Diagnosos Platform FH-DO repository!

Before you start, please take a look to the labels created for issue definition.

Labels are defined as follows 

- `New_feature`: Use this label to request a new feature you think would be useful for your and other's work.
- `Bug`: As this is a work in progress, many bugs will appear as you test the platform. Please inform about them using this label.
- `Testing`: Use this label to create an issue that requires further testing. Some features might be developed but not tested yet. Therefore, you could contribute by testing them in your environment.
- `Enhacement`: Some features are already implemented but can be enhanced with new approaches or extra stuff.
- `Question`: Use this label only to request some assitance.
- `For-approval`: Use this label once all the tasks of an issue have been completed and you request for approval before a merge request.
- `Backlog`: Once the issue has been registered and validated by the mantainer, it will be labeled as backlog.
- `On-progress`: Use this label to mark that you have started to work in solving a certain issue. Please only work in one issue at the time.


## Creating a Request

Requests are created via issues but MUST be properly formated to be taken into consideration. To create a request follow these steps:

1. Create the request of a new feature with the keyword `REQ` before the name of the request. Name it with a proper and descriptive name. Do not exceeed 12 words. 

2. In the issue description follow this template:

-------------------------------------

**Feature Description**  
Describe the solution you'd like and for what you will use it. Add a detailed explanation of the context and any observation.



**Technologies Considered**  
Have you considered any technology that can help to achieve this?

-------------------------------------

3.  Add the `Request` label to the issue.

4. Share the link to your public gitlab repository where you have implemented the code to be used during feature implementation (without this, the request cannot be processed).

5. Once your request has been processed and confirmed, a Jira ticket will be created to it and we will get back to you to provide a implementation time (approx).

## Reporting a Bug

Bugs are reported via issues but MUST be properly formated to be taken into consideration. To report a bug follow these steps:

1. Create the bug report with the keyword `BUG` before the name of the request. Name it with a proper and descriptive name. Do not exceeed 12 words. 

2. In the issue description follow this template:

-------------------------------------

**Bug Description**  
Describe the bug you have found. Add a detailed explanation of the context and any observation.

**How to replicate**
Detail what you have done when the bug appeared. Provide instructions to be able to replicate it.
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '...'
3. Run command '...'
4. See error

**Expected Behavior**
A clear and concise description of what you expected to happen.

**Actual Behavior**
What actually happens instead of the expected behavior.

**Possible Solutions**  
Have you considered any solution that can help to fix the bug?

**Screenshots / Logs**
If applicable, add screenshots, console logs, or error messages to help explain your problem.

**Environment**
Describe your environment, what version of the platform you are using, what is the set-up you implemented, etc.
Add any other context about the problem here (e.g., network setup, specific configuration, dependency versions, etc.).

-------------------------------------

3.  Add the `Bug` label to the issue.
4. Once your bug has been processed and confirmed, a Jira ticket will be created to it.

## Git Branching Model

This project uses a branching model based on GitFlow. The main branches are:

- `main`: This branch contains production-ready code. Direct commits to this branch are not allowed.
- `dev`: This is the main development branch. All new feature branches should be created from `dev`. When a feature is complete, it is merged back into `dev`.

### Feature Branches

For new features or bug fixes, create a branch from `dev` using the Jira ticket number.

- **New Features**: `feat/<ticket-number>` (e.g., `feat/EAS-14`)
- **Bug Fixes**: `bugfix/<ticket-number>` (e.g., `bugfix/EAS-15`)

## Project Structure

To maintain a consistent structure, please follow these guidelines when adding new features to the API:

### API Routes

- All new API endpoints (routes) should be added to `api/src/edpapi_fh_dortmund_project_emulate/app.py`. This file serves as the central router for the application.

### Services

- **Create a new feature module**: For a new feature, create a new directory under `api/src/edpapi_fh_dortmund_project_emulate/<feature_name>/`.
- **Service Implementation**: Inside the new directory, create your service file (e.g., `<feature_name>_service.py`).
- **Abstract Base Class (Optional)**: If the service design can benefit from abstraction, define an interface in `<feature_name>/<FeatureName>Service.py`.
- **Service Instantiation**: Instantiate your new service in `api/src/edpapi_fh_dortmund_project_emulate/app.py` and ensure its dependencies are injected correctly.

### Pydantic Models

- **Feature-specific models**: If a model is only used by a single feature, place it within that feature's module directory (e.g., `api/src/edpapi_fh_dortmund_project_emulate/<feature_name>/models.py`).
- **Shared models**: If a model needs to be shared across multiple components, add it to the shared data packages located in `common/src/seqam_data_fh_dortmund_project_emulate/`.

## Contribution Methodology

Open and considered issues will be put in the backlog and labeled by the `Backlog` label. Tickets from Jira will be then assigned in Sprints based on their priority.

Please select only one ticket at the time and assign yourself to solve it. 

Depending on the complexity of the ticket, several subtasks can be created. The person solving the issue must create the subtasks. As a guideline, try to calculate that each subtask does not take longer than 2 days to be solved.  Once, finished, tickets must be set to `Under-test` state. Afterwards, they can be marked as `Completed` or go back to `On-progress`.

1. Assign the label `On-progress` to your issue.

2. Create a branch from the `dev` branch using the naming convention defined above. You can use the provided script:
   ```bash
   ./scripts/new-dev-branch.sh <branch-name>
   ```
   Replace `<branch-name>` with your branch name (e.g., `feat/EAS-14`).

3. Before implementing the code consider that every single piece of code change/incorporation/optimization/etc. in this repo is to be done following the next steps:  

* While you implement your solution, comment important things you have tried to solve the issue (we will use these comments as a guide for other contributors to follow if they have to implement something similar or continue with your work)
* Make commits for small changes, dont make only one commit for the complete issue (unless it was extremely simple). Finally, make sure to commit your changes in the branch you have created.
* Once finished with the issue, assign the label `For-approval` to it. 
* Do not create the merge request until you have notified about it to the main developer (Iurii)
* Create the merge request to merge your branch into `dev`.
* Implement all requested changes.

_Important: DO NOT merge a branch without prior confirmation and approval of other members._



## Questions and Doubts

* Any question/doubt about SW architecture or implementation is to be written as an issue using the keyword `QST` before the name of the request. Remember to also label the issue with the `Question` label.

