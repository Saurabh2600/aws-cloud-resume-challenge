# AWS Cloud Resume Challenge: Serverless Resume Website with a Visitor Counter

A static resume website served from a private S3 bucket through CloudFront on a custom HTTPS domain, with a serverless visitor counter (Lambda Function URL + DynamoDB), a GitHub Actions deployment workflow, and the infrastructure described in Terraform.

> Hands-on lab based on the [Cloud Resume Challenge](https://cloudresumechallenge.dev/). The lab resources were deleted after completion (see [Cleanup](#cleanup)), so there is no live URL. The screenshots below record the build.

## Architecture

```mermaid
flowchart LR
    visitor([Visitor browser])
    dev([Developer])

    subgraph dns [DNS and TLS]
        r53[Route 53<br/>hosted zone and alias record]
        acm[ACM<br/>public certificate]
    end

    subgraph frontend [Frontend]
        cf[CloudFront<br/>distribution]
        s3[(S3 bucket, private<br/>index.html and index.js)]
    end

    subgraph backend [Visitor counter API]
        url[Lambda Function URL]
        fn[Lambda<br/>Python handler]
        ddb[(DynamoDB table<br/>resume-challenges)]
    end

    subgraph delivery [Delivery]
        gh[GitHub Actions]
        tf[Terraform]
    end

    visitor -->|resolve domain| r53
    r53 -->|alias record| cf
    visitor -->|HTTPS request| cf
    acm -.->|TLS certificate| cf
    cf -->|origin access control| s3
    visitor -->|fetch view count| url
    url --> fn
    fn -->|get item, put item| ddb
    dev -->|git push| gh
    gh -->|sync files, invalidate cache| s3
    dev -->|validate and plan| tf
    tf -.->|infrastructure as code| cf
```

**Request flow:** the browser resolves the domain in Route 53, loads the page from CloudFront (which reads the files from the private S3 bucket), then the page's JavaScript calls the Lambda Function URL. The function increments a counter in DynamoDB and returns the new value as JSON.

## Final result

The site on its custom domain over HTTPS, with the live view count in the top right corner:

![Final site on the custom domain](screenshots/13-terraform-tests/133-final-site.jpg)

The counter API called directly in a browser:

![JSON response from the Function URL](screenshots/04-api-test/029-api-response-json.jpg)

## Objective

Build and deploy a personal resume website on AWS without managing any servers, and show the full path from a local HTML file to a production-style setup: private storage, a CDN, HTTPS on a custom domain, a small backend API with a database, automated deployment and infrastructure as code.

## Use case

*Example scenario, not a real client or production project.*

A job seeker wants an online resume that loads quickly anywhere in the world, costs close to nothing when nobody is visiting, and shows how many people have viewed it. A virtual machine would cost money around the clock and need patching. With this design the static pages are cached at CloudFront edge locations, the view counter only runs (and only bills) when a visitor opens the page, and every change pushed to GitHub is deployed automatically.

## AWS services used

| Service | Role in this lab |
|---|---|
| Amazon S3 | Private bucket that stores `index.html` and `index.js` |
| Amazon CloudFront | CDN and HTTPS endpoint in front of the bucket, with default root object and cache invalidation |
| AWS Certificate Manager | Public TLS certificates, validated through DNS |
| Amazon Route 53 | Public hosted zone, alias record to CloudFront, certificate validation records |
| AWS Lambda | Python function behind a Function URL that increments and returns the view count |
| Amazon DynamoDB | On-demand table holding the counter item |
| AWS IAM | Execution role and permissions for the function |
| Amazon CloudWatch Logs | Function logs |
| AWS CloudShell | Browser shell used to install and run Terraform |

Other tools: Terraform 1.9.5, GitHub Actions, Python 3 with pytest, VS Code, and a domain from an external registrar.

## Prerequisites

- An AWS account and an IAM user or role with permissions for the services above
- A registered domain name and access to its nameserver settings at the registrar
- A GitHub account
- Git and Python 3.10 or later locally (for the unit tests)
- Basic HTML, JavaScript and Python

Cost note: almost everything fits in the AWS free tier at lab traffic levels. A Route 53 hosted zone and the domain registration are the paid parts, so delete the hosted zone when you finish.

## Step-by-step guide

Everything was built in the AWS console in `us-east-1`. Each stage below is collapsed; click to expand it.

<details>
<summary><b>Stage 1: Create the Lambda function and Function URL</b> (10 screenshots)</summary>

Create the Python function that will count visits, and give it a public HTTPS endpoint (Function URL) that the website can call.

**1.1** Search for Lambda in the AWS console.

![search lambda](screenshots/01-lambda/001-search-lambda.jpg)

**1.2** Lambda landing page. Choose **Create a function**.

![lambda home](screenshots/01-lambda/002-lambda-home.jpg)

**1.3** Author from scratch: function name, Python runtime, x86_64 architecture.

![create function basics](screenshots/01-lambda/003-create-function-basics.jpg)

**1.4** Enable a Function URL with auth type NONE. The console shows the resource policy that makes the URL public.

![enable function url](screenshots/01-lambda/004-enable-function-url.jpg)

**1.5** Leave invoke mode as BUFFERED and add a `Project = CRC` tag for cost tracking.

![function tags](screenshots/01-lambda/005-function-tags.jpg)

**1.6** Function created. The overview shows the function ARN and the Function URL.

![function created](screenshots/01-lambda/006-function-created.jpg)

**1.7** First version of the handler: read the item, add one, write it back.

![code first version](screenshots/01-lambda/007-code-first-version.jpg)

**1.8** Improved handler: handles a missing item and returns a JSON response with a CORS header. Changes are not deployed yet.

![code with error handling](screenshots/01-lambda/008-code-with-error-handling.jpg)

**1.9** Click **Deploy**. The banner confirms the function was updated.

![code deployed](screenshots/01-lambda/009-code-deployed.jpg)

**1.10** General configuration: 128 MB memory, 3 second timeout.

![general configuration](screenshots/01-lambda/010-general-configuration.jpg)

</details>

<details>
<summary><b>Stage 2: Give the function access to DynamoDB</b> (5 screenshots)</summary>

The default execution role can only write logs. Attach DynamoDB permissions so the function can read and write the counter.

**2.1** Configuration > Permissions: the execution role only allows CloudWatch Logs actions.

![execution role](screenshots/02-iam/011-execution-role.jpg)

**2.2** Open the role in IAM. Two policies are attached by default.

![iam role summary](screenshots/02-iam/012-iam-role-summary.jpg)

**2.3** Add permissions > Attach policies.

![add permissions menu](screenshots/02-iam/013-add-permissions-menu.jpg)

**2.4** Search for `dynamodb` and select the DynamoDB access policies.

![attach dynamodb policy](screenshots/02-iam/014-attach-dynamodb-policy.jpg)

**2.5** Policies attached. The role now has four policies.

![policies attached](screenshots/02-iam/015-policies-attached.jpg)

</details>

<details>
<summary><b>Stage 3: Create the DynamoDB table</b> (10 screenshots)</summary>

Create an on-demand table with a string partition key `id`, then add a first item to hold the view count.

**3.1** Search for DynamoDB.

![search dynamodb](screenshots/03-dynamodb/016-search-dynamodb.jpg)

**3.2** DynamoDB dashboard. Choose **Create table**.

![dynamodb dashboard](screenshots/03-dynamodb/017-dynamodb-dashboard.jpg)

**3.3** Table name `resume-challenges`, partition key `id` (String), default settings.

![create table](screenshots/03-dynamodb/018-create-table.jpg)

**3.4** Default settings: on-demand capacity, encryption with an AWS owned key.

![table settings](screenshots/03-dynamodb/019-table-settings.jpg)

**3.5** The table is Active.

![table active](screenshots/03-dynamodb/020-table-active.jpg)

**3.6** Actions menu on the table (deletion protection can be turned on here).

![table actions menu](screenshots/03-dynamodb/021-table-actions-menu.jpg)

**3.7** Explore items: the table is empty.

![explore items empty](screenshots/03-dynamodb/022-explore-items-empty.jpg)

**3.8** Create item: add a new attribute of type Number.

![create item add attribute](screenshots/03-dynamodb/023-create-item-add-attribute.jpg)

**3.9** Item with `id = 0` and `views = 1`.

![create item views](screenshots/03-dynamodb/024-create-item-views.jpg)

**3.10** The item appears in the table.

![item created](screenshots/03-dynamodb/025-item-created.jpg)

</details>

<details>
<summary><b>Stage 4: Fix the code and test the API</b> (6 screenshots)</summary>

The first test surfaced a mismatch between the table name in the code and the real table. After fixing and redeploying, the Function URL returns the count.

**4.1** Correct the table name in the code to `resume-challenges` (the first version had a typo).

![fix table name](screenshots/04-api-test/026-fix-table-name.jpg)

**4.2** Redeploy the function.

![redeployed](screenshots/04-api-test/027-redeployed.jpg)

**4.3** Copy the Function URL from the function overview.

![function url](screenshots/04-api-test/028-function-url.jpg)

**4.4** Open the Function URL in a browser. It returns `{"views": 5}` and the number grows on each refresh.

![api response json](screenshots/04-api-test/029-api-response-json.jpg)

**4.5** DynamoDB now holds the item `id = 1` written by the function, with the live count.

![dynamodb counter updated](screenshots/04-api-test/030-dynamodb-counter-updated.jpg)

**4.6** Copy the Function URL again for the frontend.

![copy function url](screenshots/04-api-test/031-copy-function-url.jpg)

</details>

<details>
<summary><b>Stage 5: Connect the frontend and upload it to S3</b> (13 screenshots)</summary>

Point the website JavaScript at the Function URL, then create a private S3 bucket and upload the site files.

**5.1** `index.js`: fetch the Function URL and write the view count into the page.

![index js counter](screenshots/05-s3-frontend/032-index-js-counter.jpg)

**5.2** Search for S3.

![search s3](screenshots/05-s3-frontend/033-search-s3.jpg)

**5.3** S3 landing page. Choose **Create bucket**.

![s3 home](screenshots/05-s3-frontend/034-s3-home.jpg)

**5.4** General purpose bucket in us-east-1 with a globally unique name.

![create bucket](screenshots/05-s3-frontend/035-create-bucket.jpg)

**5.5** Add a `Project` tag and keep default encryption (SSE-S3) with the bucket key enabled.

![bucket encryption](screenshots/05-s3-frontend/036-bucket-encryption.jpg)

**5.6** Bucket created.

![bucket created](screenshots/05-s3-frontend/037-bucket-created.jpg)

**5.7** The bucket has no objects yet.

![bucket empty](screenshots/05-s3-frontend/038-bucket-empty.jpg)

**5.8** Upload page.

![upload page](screenshots/05-s3-frontend/039-upload-page.jpg)

**5.9** Local project folder with `index.html` and `index.js`.

![local files](screenshots/05-s3-frontend/040-local-files.jpg)

**5.10** File picker opened on the project folder.

![file picker](screenshots/05-s3-frontend/041-file-picker.jpg)

**5.11** Both files selected.

![files selected](screenshots/05-s3-frontend/042-files-selected.jpg)

**5.12** Two files ready to upload.

![upload review](screenshots/05-s3-frontend/043-upload-review.jpg)

**5.13** Upload succeeded.

![upload succeeded](screenshots/05-s3-frontend/044-upload-succeeded.jpg)

</details>

<details>
<summary><b>Stage 6: Create the CloudFront distribution</b> (10 screenshots)</summary>

Put CloudFront in front of the bucket so the site is served over HTTPS from edge locations while the bucket stays private.

**6.1** Search for CloudFront.

![search cloudfront](screenshots/06-cloudfront/045-search-cloudfront.jpg)

**6.2** No distributions yet. Choose **Create distribution**.

![distributions empty](screenshots/06-cloudfront/046-distributions-empty.jpg)

**6.3** Step 1: distribution name, single website or app.

![distribution name](screenshots/06-cloudfront/047-distribution-name.jpg)

**6.4** Step 2: choose Amazon S3 as the origin type.

![origin type s3](screenshots/06-cloudfront/048-origin-type-s3.jpg)

**6.5** Browse S3 and select the website bucket.

![select bucket](screenshots/06-cloudfront/049-select-bucket.jpg)

**6.6** The S3 origin is filled in.

![origin selected](screenshots/06-cloudfront/050-origin-selected.jpg)

**6.7** Keep **Allow private S3 bucket access to CloudFront** selected, with the recommended origin and cache settings.

![private bucket access](screenshots/06-cloudfront/051-private-bucket-access.jpg)

**6.8** Step 3: WAF protections were not enabled for this lab (see Security choices).

![waf option](screenshots/06-cloudfront/052-waf-option.jpg)

**6.9** Review and create.

![review create](screenshots/06-cloudfront/053-review-create.jpg)

**6.10** Distribution created. Status is Deploying.

![distribution created](screenshots/06-cloudfront/054-distribution-created.jpg)

</details>

<details>
<summary><b>Stage 7: Request a certificate and set the default root object</b> (11 screenshots)</summary>

Request a public certificate for the domain, and tell CloudFront to serve `index.html` when someone opens the root URL.

**7.1** Edit the distribution settings. Follow **Request certificate** to open ACM.

![edit settings](screenshots/07-acm-root-object/055-edit-settings.jpg)

**7.2** ACM: request a public certificate.

![request public certificate](screenshots/07-acm-root-object/056-request-public-certificate.jpg)

**7.3** Open the domain registrar account to confirm the domain.

![registrar account](screenshots/07-acm-root-object/057-registrar-account.jpg)

**7.4** The registered domain used for this lab.

![registrar domain](screenshots/07-acm-root-object/058-registrar-domain.jpg)

**7.5** Enter the domain name, keep export disabled and choose DNS validation.

![certificate domain](screenshots/07-acm-root-object/059-certificate-domain.jpg)

**7.6** Key algorithm RSA 2048.

![certificate key algorithm](screenshots/07-acm-root-object/060-certificate-key-algorithm.jpg)

**7.7** Certificate requested. Status is Pending validation until the DNS record exists.

![certificate pending](screenshots/07-acm-root-object/061-certificate-pending.jpg)

**7.8** Copy the CNAME name that ACM needs for validation.

![copy cname name](screenshots/07-acm-root-object/062-copy-cname-name.jpg)

**7.9** Back in CloudFront: set the default root object to `index.html`.

![default root object](screenshots/07-acm-root-object/063-default-root-object.jpg)

**7.10** Settings saved. The distribution is deploying.

![settings updated](screenshots/07-acm-root-object/064-settings-updated.jpg)

**7.11** Deployment finished. The default root object is `index.html`.

![distribution deployed](screenshots/07-acm-root-object/065-distribution-deployed.jpg)

</details>

<details>
<summary><b>Stage 8: Test through CloudFront and invalidate the cache</b> (7 screenshots)</summary>

Open the CloudFront domain to confirm the site and counter work end to end, then invalidate the cache so new uploads are served immediately.

**8.1** Open the distribution domain name in a browser.

![open cloudfront domain](screenshots/08-cloudfront-test/066-open-cloudfront-domain.jpg)

**8.2** The site loads through CloudFront and the counter shows 14 views.

![site via cloudfront](screenshots/08-cloudfront-test/067-site-via-cloudfront.jpg)

**8.3** Invalidations tab: none yet.

![invalidations empty](screenshots/08-cloudfront-test/068-invalidations-empty.jpg)

**8.4** Create an invalidation for `/*`.

![create invalidation](screenshots/08-cloudfront-test/069-create-invalidation.jpg)

**8.5** Invalidation in progress.

![invalidation in progress](screenshots/08-cloudfront-test/070-invalidation-in-progress.jpg)

**8.6** Invalidation completed.

![invalidation completed](screenshots/08-cloudfront-test/071-invalidation-completed.jpg)

**8.7** Reload the site: the count has increased to 19.

![site after invalidation](screenshots/08-cloudfront-test/072-site-after-invalidation.jpg)

</details>

<details>
<summary><b>Stage 9: Route 53 hosted zone, nameservers and alias record</b> (17 screenshots)</summary>

Create a public hosted zone, point the registrar at the Route 53 nameservers, and add an alias record that sends the domain to CloudFront.

**9.1** Search for Route 53.

![search route53](screenshots/09-route53-dns/073-search-route53.jpg)

**9.2** Route 53 landing page.

![route53 home](screenshots/09-route53-dns/074-route53-home.jpg)

**9.3** Choose **Create hosted zones**.

![create hosted zones](screenshots/09-route53-dns/075-create-hosted-zones.jpg)

**9.4** Public hosted zone for the domain.

![hosted zone config](screenshots/09-route53-dns/076-hosted-zone-config.jpg)

**9.5** Add a `Project` tag and create the zone.

![hosted zone tag](screenshots/09-route53-dns/077-hosted-zone-tag.jpg)

**9.6** Zone created with its NS and SOA records. Note the four nameservers.

![hosted zone created](screenshots/09-route53-dns/078-hosted-zone-created.jpg)

**9.7** Registrar dashboard for the domain.

![registrar dashboard](screenshots/09-route53-dns/079-registrar-dashboard.jpg)

**9.8** The registrar is still using an older set of nameservers.

![registrar old nameservers](screenshots/09-route53-dns/080-registrar-old-nameservers.jpg)

**9.9** Route 53 NS record details: the four values to copy.

![route53 ns record](screenshots/09-route53-dns/081-route53-ns-record.jpg)

**9.10** Registrar: choose custom nameservers and start entering the Route 53 values.

![edit nameservers](screenshots/09-route53-dns/082-edit-nameservers.jpg)

**9.11** All four Route 53 nameservers entered.

![all nameservers entered](screenshots/09-route53-dns/083-all-nameservers-entered.jpg)

**9.12** Confirm the nameserver change.

![confirm nameserver change](screenshots/09-route53-dns/084-confirm-nameserver-change.jpg)

**9.13** Nameserver list at the registrar before the change shows up.

![nameservers before refresh](screenshots/09-route53-dns/085-nameservers-before-refresh.jpg)

**9.14** Route 53: create a record for the root domain, type A.

![create record](screenshots/09-route53-dns/086-create-record.jpg)

**9.15** Turn on Alias and choose **Alias to CloudFront distribution**.

![alias target list](screenshots/09-route53-dns/087-alias-target-list.jpg)

**9.16** Select the distribution as the alias target.

![alias to cloudfront](screenshots/09-route53-dns/088-alias-to-cloudfront.jpg)

**9.17** The A (alias) record now sits next to NS and SOA.

![alias record created](screenshots/09-route53-dns/089-alias-record-created.jpg)

</details>

<details>
<summary><b>Stage 10: Wildcard certificate with DNS validation</b> (11 screenshots)</summary>

Request a wildcard certificate and prove domain ownership by adding the ACM validation CNAME to the hosted zone.

**10.1** Search for Certificate Manager.

![search acm](screenshots/10-wildcard-cert/090-search-acm.jpg)

**10.2** Certificate list in us-east-1.

![certificates empty](screenshots/10-wildcard-cert/091-certificates-empty.jpg)

**10.3** Request a public certificate for `*.<domain>` with DNS validation.

![wildcard domain](screenshots/10-wildcard-cert/092-wildcard-domain.jpg)

**10.4** RSA 2048 and a `project` tag.

![wildcard key and tag](screenshots/10-wildcard-cert/093-wildcard-key-and-tag.jpg)

**10.5** Certificate is Pending validation. ACM shows the CNAME name.

![wildcard pending](screenshots/10-wildcard-cert/094-wildcard-pending.jpg)

**10.6** Scroll right to copy the CNAME value.

![wildcard cname value](screenshots/10-wildcard-cert/095-wildcard-cname-value.jpg)

**10.7** Route 53: create the CNAME validation record.

![create validation record](screenshots/10-wildcard-cert/096-create-validation-record.jpg)

**10.8** The hosted zone now has four records.

![validation record created](screenshots/10-wildcard-cert/097-validation-record-created.jpg)

**10.9** Certificate list: still Pending validation.

![certificate still pending](screenshots/10-wildcard-cert/098-certificate-still-pending.jpg)

**10.10** A few minutes later the certificate is Issued.

![certificate issued](screenshots/10-wildcard-cert/099-certificate-issued.jpg)

**10.11** CloudFront distribution is Enabled and ready for the custom domain.

![distribution enabled](screenshots/10-wildcard-cert/100-distribution-enabled.jpg)

</details>

<details>
<summary><b>Stage 11: Attach the custom domain and HTTPS to CloudFront</b> (11 screenshots)</summary>

Add the domain as an alternate domain name on the distribution, attach a certificate, and confirm the site loads on the custom domain.

**11.1** Registrar DNS page for the domain.

![registrar dns page](screenshots/11-custom-domain/101-registrar-dns-page.jpg)

**11.2** CloudFront > Add domain: enter the domain to serve.

![add domain](screenshots/11-custom-domain/102-add-domain.jpg)

**11.3** CloudFront reports no certificate covers the root domain yet (the wildcard does not cover the apex).

![tls certificate needed](screenshots/11-custom-domain/103-tls-certificate-needed.jpg)

**11.4** Let CloudFront create the certificate. It provisions it in ACM and adds the Route 53 records.

![creating certificate](screenshots/11-custom-domain/104-creating-certificate.jpg)

**11.5** Certificate created and selected.

![certificate created](screenshots/11-custom-domain/105-certificate-created.jpg)

**11.6** Review the domain and certificate.

![review domain changes](screenshots/11-custom-domain/106-review-domain-changes.jpg)

**11.7** Distribution updated: alternate domain name, custom SSL certificate and TLSv1.2_2021 policy.

![distribution updated](screenshots/11-custom-domain/107-distribution-updated.jpg)

**11.8** Deployment finished with the custom domain attached.

![distribution with domain](screenshots/11-custom-domain/108-distribution-with-domain.jpg)

**11.9** The registrar now shows the Route 53 nameservers.

![registrar new nameservers](screenshots/11-custom-domain/109-registrar-new-nameservers.jpg)

**11.10** Open the custom domain in a browser.

![open custom domain](screenshots/11-custom-domain/110-open-custom-domain.jpg)

**11.11** The site loads on the custom domain over HTTPS with 22 views.

![site on custom domain](screenshots/11-custom-domain/111-site-on-custom-domain.jpg)

</details>

<details>
<summary><b>Stage 12: CI/CD with GitHub Actions</b> (4 screenshots)</summary>

Push the project to GitHub and let a workflow deploy the website on every push to `main`.

**12.1** GitHub dashboard. Choose **New** repository.

![github dashboard](screenshots/12-github-actions/112-github-dashboard.jpg)

**12.2** Create a public repository for the project.

![create repository](screenshots/12-github-actions/113-create-repository.jpg)

**12.3** Empty repository with the commands to push existing code.

![repository created](screenshots/12-github-actions/114-repository-created.jpg)

**12.4** Actions tab: the **Deploy Website to AWS** workflow run succeeded.

![workflow run success](screenshots/12-github-actions/115-workflow-run-success.jpg)

</details>

<details>
<summary><b>Stage 13: Terraform in CloudShell and unit tests</b> (18 screenshots)</summary>

Install Terraform in AWS CloudShell, validate and plan the infrastructure as code, and unit test the Lambda handler locally.

**13.1** Open CloudShell from the console search.

![search cloudshell](screenshots/13-terraform-tests/116-search-cloudshell.jpg)

**13.2** `sudo yum upgrade`: list of packages to upgrade.

![yum upgrade](screenshots/13-terraform-tests/117-yum-upgrade.jpg)

**13.3** `sudo yum update -y`.

![yum update](screenshots/13-terraform-tests/118-yum-update.jpg)

**13.4** Update complete.

![update complete](screenshots/13-terraform-tests/119-update-complete.jpg)

**13.5** `sudo yum install -y wget unzip` (already installed).

![install wget unzip](screenshots/13-terraform-tests/120-install-wget-unzip.jpg)

**13.6** Download the Terraform 1.9.5 zip.

![download terraform](screenshots/13-terraform-tests/121-download-terraform.jpg)

**13.7** Unzip it.

![unzip terraform](screenshots/13-terraform-tests/122-unzip-terraform.jpg)

**13.8** Move the binary to `/usr/local/bin` and check the version.

![terraform version](screenshots/13-terraform-tests/123-terraform-version.jpg)

**13.9** Clone the project repository.

![git clone](screenshots/13-terraform-tests/124-git-clone.jpg)

**13.10** `terraform init` starts downloading the AWS provider.

![terraform init start](screenshots/13-terraform-tests/125-terraform-init-start.jpg)

**13.11** Terraform initialised successfully.

![terraform init done](screenshots/13-terraform-tests/126-terraform-init-done.jpg)

**13.12** `terraform validate`: the configuration is valid.

![terraform validate](screenshots/13-terraform-tests/127-terraform-validate.jpg)

**13.13** `terraform fmt` then `terraform plan`. The plan starts with the ACM certificate.

![terraform plan start](screenshots/13-terraform-tests/128-terraform-plan-start.jpg)

**13.14** End of the plan: S3 bucket policy and public access block, **12 to add, 0 to change, 0 to destroy**.

![terraform plan summary](screenshots/13-terraform-tests/129-terraform-plan-summary.jpg)

**13.15** Unit tests in VS Code with mocked DynamoDB. Running pytest against the wrong file collected 0 tests, which showed the test file has to be the target.

![unit tests vscode](screenshots/13-terraform-tests/130-unit-tests-vscode.jpg)

**13.16** CloudShell Actions menu (upload or download files).

![cloudshell actions](screenshots/13-terraform-tests/131-cloudshell-actions.jpg)

**13.17** Delete the CloudShell environment when finished.

![delete cloudshell env](screenshots/13-terraform-tests/132-delete-cloudshell-env.jpg)

**13.18** Final check: the live site on the custom domain with 37 views.

![final site](screenshots/13-terraform-tests/133-final-site.jpg)

</details>

<details>
<summary><b>Stage 14: Cleanup</b> (27 screenshots)</summary>

Delete everything in dependency order so nothing keeps billing.

**14.1** CloudFront: select the distribution.

![select distribution](screenshots/14-cleanup/134-select-distribution.jpg)

**14.2** Disable it first (a distribution must be disabled before it can be deleted).

![disable distribution](screenshots/14-cleanup/135-disable-distribution.jpg)

**14.3** Status Disabled, change deploying.

![distribution disabling](screenshots/14-cleanup/136-distribution-disabling.jpg)

**14.4** Once deployed, Delete becomes available.

![distribution disabled](screenshots/14-cleanup/137-distribution-disabled.jpg)

**14.5** Confirm deletion of the distribution.

![delete distribution](screenshots/14-cleanup/138-delete-distribution.jpg)

**14.6** S3: the website bucket.

![s3 buckets](screenshots/14-cleanup/139-s3-buckets.jpg)

**14.7** Select the bucket.

![select bucket](screenshots/14-cleanup/140-select-bucket.jpg)

**14.8** Empty the bucket (type `permanently delete`).

![empty bucket](screenshots/14-cleanup/141-empty-bucket.jpg)

**14.9** Delete the bucket by typing its name.

![delete bucket](screenshots/14-cleanup/142-delete-bucket.jpg)

**14.10** DynamoDB: select the table.

![select table](screenshots/14-cleanup/143-select-table.jpg)

**14.11** Delete the table and its CloudWatch alarms.

![delete table](screenshots/14-cleanup/144-delete-table.jpg)

**14.12** Lambda: select the function.

![select function](screenshots/14-cleanup/145-select-function.jpg)

**14.13** Actions > Delete.

![function delete action](screenshots/14-cleanup/146-function-delete-action.jpg)

**14.14** Confirm. Logs and the IAM role are kept, so delete those separately.

![delete function](screenshots/14-cleanup/147-delete-function.jpg)

**14.15** Route 53: the hosted zone still has four records.

![hosted zones](screenshots/14-cleanup/148-hosted-zones.jpg)

**14.16** Select the ACM validation CNAME record.

![select cname record](screenshots/14-cleanup/149-select-cname-record.jpg)

**14.17** Delete it.

![delete cname record](screenshots/14-cleanup/150-delete-cname-record.jpg)

**14.18** Select the A (alias) record.

![select alias record](screenshots/14-cleanup/151-select-alias-record.jpg)

**14.19** Delete it.

![delete alias record](screenshots/14-cleanup/152-delete-alias-record.jpg)

**14.20** Only NS and SOA remain. Select the hosted zone.

![select hosted zone](screenshots/14-cleanup/153-select-hosted-zone.jpg)

**14.21** Delete the hosted zone.

![delete hosted zone](screenshots/14-cleanup/154-delete-hosted-zone.jpg)

**14.22** ACM: select both certificates.

![select certificates](screenshots/14-cleanup/155-select-certificates.jpg)

**14.23** More actions > Delete.

![certificates delete action](screenshots/14-cleanup/156-certificates-delete-action.jpg)

**14.24** Confirm deletion.

![delete certificates](screenshots/14-cleanup/157-delete-certificates.jpg)

**14.25** One certificate remains.

![remaining certificate](screenshots/14-cleanup/158-remaining-certificate.jpg)

**14.26** More actions > Delete.

![remaining certificate delete](screenshots/14-cleanup/159-remaining-certificate-delete.jpg)

**14.27** Confirm. All lab resources are removed.

![delete remaining certificate](screenshots/14-cleanup/160-delete-remaining-certificate.jpg)

</details>

## Commands

Test the counter API:

```bash
curl https://YOUR-FUNCTION-URL-ID.lambda-url.us-east-1.on.aws/
# {"views": 5}
```

Upload the site and refresh the CDN from the command line (the same two commands the GitHub Actions workflow runs):

```bash
aws s3 sync website/ s3://YOUR-BUCKET-NAME --delete
aws cloudfront create-invalidation --distribution-id YOUR-DISTRIBUTION-ID --paths "/*"
```

Install Terraform in CloudShell and check the configuration:

```bash
sudo yum update -y
sudo yum install -y wget unzip
wget https://releases.hashicorp.com/terraform/1.9.5/terraform_1.9.5_linux_amd64.zip
unzip terraform_1.9.5_linux_amd64.zip
sudo mv terraform /usr/local/bin/
terraform -version

git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO/terraform
cp terraform.tfvars.example terraform.tfvars   # then fill in your own values
terraform init
terraform fmt
terraform validate
terraform plan
```

Run the unit tests (no AWS access needed, DynamoDB is mocked):

```bash
pip install boto3 pytest
pytest -q
```

## Problems I hit and how I fixed them

| Problem | Cause | Fix |
|---|---|---|
| The function could not find its table | The table name in the code did not match the real table name | Corrected the name in the code and redeployed |
| The counter did not move on the item I created by hand | The code read `id = 1` but the manual item used `id = 0` | Added handling for a missing item so the function creates its own item on the first call |
| The new hosted zone was not being used for the domain | The registrar still pointed to an older set of nameservers | Replaced them with the four nameservers from the Route 53 NS record |
| The certificate stayed in "Pending validation" | ACM waits for a validation CNAME record in DNS | Created the CNAME in the hosted zone, and the status changed to Issued within minutes |
| CloudFront could not find a certificate for the root domain | A wildcard certificate (`*.domain`) does not cover the root domain itself | Let CloudFront create a certificate for the root domain |
| `pytest` reported "collected 0 items" | pytest was pointed at the handler file, which contains no tests | Ran pytest against the test file |

## Security choices

What the lab does well:

- **The S3 bucket is private.** Block Public Access stays on and CloudFront reads objects through origin access control, so nobody can bypass the CDN and hit the bucket directly.
- **Encryption at rest** with SSE-S3 on the bucket and AWS owned keys on the DynamoDB table.
- **HTTPS only for visitors**, with an ACM certificate and the `TLSv1.2_2021` security policy on CloudFront.
- **DNS validation** for certificates, so ACM can renew them automatically.
- **No credentials in code.** The deployment workflow reads AWS credentials from encrypted GitHub secrets, and `.gitignore` excludes Terraform state, variable files and key files.
- **Tags** (`Project = CRC`) on resources so they are easy to find and clean up.

What I would tighten before calling it production-ready:

| Lab setting | Risk | Better choice |
|---|---|---|
| Full-access DynamoDB managed policy on the function role | Far more permission than the function needs | A policy with only `dynamodb:GetItem` and `dynamodb:PutItem` on this one table (this is what `terraform/main.tf` uses) |
| Function URL with auth type NONE and `Access-Control-Allow-Origin: *` | Anyone can call the URL and inflate the counter from any site | Restrict the CORS origin to the site domain, and put the function behind CloudFront or API Gateway with throttling |
| AWS WAF not enabled on CloudFront | No rate limiting or managed rule protection | Enable WAF with a rate-based rule |
| Long-lived access keys in GitHub secrets | Keys can leak and do not expire | GitHub OIDC with a short-lived IAM role |
| DynamoDB deletion protection off | The table can be deleted by mistake | Turn deletion protection on outside of a lab |

## Cleanup

Delete in this order, because some resources cannot be removed while others still use them:

1. **CloudFront:** disable the distribution, wait for it to deploy, then delete it.
2. **S3:** empty the bucket, then delete it.
3. **DynamoDB:** delete the table.
4. **Lambda:** delete the function.
5. **Route 53:** delete the alias record and the validation CNAME, then delete the hosted zone (NS and SOA go with it).
6. **ACM:** delete the certificates (possible only after CloudFront stops using them).
7. **Leftovers that the console keeps:** the function's IAM execution role, its CloudWatch log group, the CloudShell home directory, and any IAM access key created for GitHub Actions. Delete these too.
8. **Registrar:** point the domain back to the registrar's default nameservers if the domain will be reused.

## Key learnings

- How a request travels from DNS to CDN to private storage, and why the bucket never needs to be public.
- CloudFront needs a default root object to serve `/`, and cached files stay cached until they expire or are invalidated.
- Certificates for CloudFront must live in `us-east-1`, a wildcard does not cover the root domain, and DNS validation depends on the nameservers actually pointing at the hosted zone.
- A Lambda Function URL is the quickest way to expose a function over HTTPS, and it comes with a trade-off in access control.
- DynamoDB returns numbers as `Decimal`, and a read-then-write counter is not atomic under concurrent requests.
- Mocking boto3 makes it possible to test Lambda logic in seconds without touching AWS.
- `terraform plan` shows exactly what will be created before anything changes.

## What's next

- Replace read-then-write with an atomic DynamoDB `UpdateItem` (`ADD views :one`).
- Move the API behind API Gateway or CloudFront with throttling, and restrict CORS to the site domain.
- Switch GitHub Actions from access keys to OIDC.
- Run `terraform apply` from the pipeline with remote state in S3 and state locking.
- Add a `www` redirect, security response headers, and CloudWatch alarms on function errors.

## Repository structure

```text
.
├── README.md
├── .gitignore
├── .github/workflows/deploy.yml     # test, sync to S3, invalidate CloudFront
├── website/
│   ├── index.html                   # resume page
│   └── index.js                     # calls the counter API
├── lambda/lambda_function.py        # visitor counter handler
├── tests/test_lambda_function.py    # unit tests with mocked DynamoDB
├── terraform/
│   ├── main.tf                      # S3, CloudFront, ACM, Route 53, DynamoDB, Lambda, IAM
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
└── screenshots/                     # one folder per stage, numbered in step order
```

## Credits

Project idea: the [Cloud Resume Challenge](https://cloudresumechallenge.dev/) by Forrest Brazeal.
