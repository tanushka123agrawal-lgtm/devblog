# AWS deployment reference

No AWS resources were provisioned or tested. The only verified implementation is the local demo. Deploy only after reviewing costs, permissions, and handling of subscriber data.

```text
                +-- static routes -- private S3 bucket (signed OAC)
HTTPS CloudFront
                +-- /api/* --------- internal ALB --> private EC2 --> SQLite on encrypted EBS
```

1. Deploy the S3/IAM template in your AWS account, initially leaving the distribution ID blank. Choose a region where [CloudFront VPC origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html) are available. Save the three stack outputs.
   ```bash
   aws cloudformation deploy --stack-name devblog-assets \
     --template-file deploy/static-origin.yml --capabilities CAPABILITY_IAM
   ```
2. Make an internal ALB and private EC2 in a suitable VPC. Set the target port to 8000 and health path to `/api/health`. Permit traffic on 8000 only from the load balancer security group. Use a supported management method such as Session Manager; don't expose SSH or give the application AWS keys. If a separate infrastructure management role is needed, don't attach the asset upload policy to EC2.
3. On the instance, install Python 3.10+ and copy only `server.py` and `public/` to `/opt/devblog` with a non-application owner. Create the `devblog` system user/group. Create a venv in `/opt/devblog/.venv` and install a supported, patched Gunicorn release approved for your environment. Copy `deploy/devblog.service` to the systemd unit directory. Put `DEVBLOG_ORIGIN=https://YOUR_DISTRIBUTION_HOSTNAME` in `/etc/devblog.env` once you know the real host. `systemctl enable --now devblog` starts a WSGI app rather than the Python development server.
4. Create a CloudFront distribution with two origins. The first is the S3 regional REST endpoint from the stack (not an S3 website endpoint) with [Origin Access Control](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) set to always sign requests. Set default root object to `index.html` and permit only GET/HEAD on the default behaviour; the viewer protocol should redirect HTTP to HTTPS. Add the ALB as a [VPC origin](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html), with HTTPS to the origin and a matching origin certificate/hostname where configured. Give `/api/*` the [CachingDisabled](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html) policy. CloudFront requires the full methods option to pass POST; the application limits methods on each route. Use an origin request policy that passes `Origin` and any required content headers, but not the viewer Host or unrelated credentials. Set `DEVBLOG_ORIGIN` on EC2 to the exact viewer HTTPS origin and restart the service. Configure the distribution to add the CSP, MIME-sniffing and referrer headers used in `server.py` for static content. Do not cache any signup requests.
5. Update the assets stack with `--parameter-overrides DistributionId=YOUR_DISTRIBUTION_ID` (keep the template and capabilities flags). The bucket then permits reads by that distribution, not anonymous users. Attach the output uploader policy to a short-lived deployment identity you control and run `deploy/upload-assets.sh YOUR_BUCKET`. It intentionally uses known-key PutObject rather than requiring broad list or delete access.
6. Check that direct unauthenticated S3 access fails, the distribution loads, article filters work, `GET /api/health` returns 200, and a test signup persists once across duplicate submits. Compare the deployed headers against the local app. Add a WAF/rate rule and monitoring before exposing a public form. Keep the SQLite state on encrypted storage and plan backups, a retention limit, and deletion procedures. In a public demo continue to request example addresses only; going live with real email would require a privacy notice, consent workflow, and separate sending/unsubscribe handling.

**Scaling boundary:** The two origins can scale independently, but the sample persists subscriptions on one EC2 instance. Do not run a fleet sharing the SQLite file: migrate to a managed database first. This repository does not include a cost estimate, custom domain, mail provider, or live deployment.

**Tear-down:** Disable and remove the demo distribution first. Remove the application compute and networking you created, delete test data, then remove the stack. The sample bucket is retained by the stack template as a safety measure; check and delete it explicitly if no longer wanted.
