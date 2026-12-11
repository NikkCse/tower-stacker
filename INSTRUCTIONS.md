# Tower Stacker on ECS Fargate (short guide)

App: Flask + Gunicorn on port 8080. Endpoints: `/` (game), `/api/info`, `/health`.
Env vars: `DIFFICULTY` (e.g. 1.0, harder = 1.5), `APP_VERSION`.
Account 598085663518 · region us-east-2 · image is ARM64 (built on M3).

## Reuse (already exist)
- VPC `snip-vpc` (vpc-055f6e9b9412408e7)
- Public subnets (ALB): subnet-049039b98ff470c7b, subnet-0fa77f94fea653d72
- Private subnets (tasks): subnet-0bd111aa244634eef, subnet-062a67ef337403b21 (NAT exists)
- SGs: ALB `snip-alb-sg` sg-0db3dfe8a3aa9b581 · tasks `snip-ecs-sg` sg-059baed5c649781b4
- Execution role: `snip-ecs-execution-role`

## Steps
1. `cd ~/Downloads && unzip tower-stacker.zip && cd tower-stacker`
2. `docker build -t tower-stacker .`
3. Free port 8080 (`docker ps` / `docker stop <id>`), then
   `docker run -p 8080:8080 -e DIFFICULTY=1.0 tower-stacker` → http://localhost:8080
4. ECR repo `tower-stacker`
5. Push:
   ```
   aws ecr get-login-password --region us-east-2 | docker login --username AWS --password-stdin 598085663518.dkr.ecr.us-east-2.amazonaws.com
   docker tag tower-stacker:latest 598085663518.dkr.ecr.us-east-2.amazonaws.com/tower-stacker:v1
   docker push 598085663518.dkr.ecr.us-east-2.amazonaws.com/tower-stacker:v1
   ```
6. Task definition `tower-stacker-task`: Fargate, Linux/ARM64, 0.25 vCPU / 0.5 GB, exec role above, container `stacker`, image `...:v1`, port 8080, env `DIFFICULTY=1.0`, `APP_VERSION=v1-on-fargate`
7. Cluster `tower-cluster` (Fargate)
8. Target group `tower-tg`: type IP, HTTP 8080, snip-vpc, health check `/health`, no targets
9. ALB `tower-alb`: internet-facing, public subnets, SG snip-alb-sg only, listener HTTP 80 → tower-tg
10. Service `tower-service`: FARGATE, desired 2, private subnets, SG snip-ecs-sg only, public IP OFF, Load balancing ON → existing tower-alb / listener 80 / tower-tg, container `stacker 8080:8080`, grace 60
11. Open the ALB DNS name. Block colours change as the ALB switches containers.

## Verify
```
aws ecs describe-services --cluster tower-cluster --services tower-service --region us-east-2 --query 'services[0].[desiredCount,networkConfiguration.awsvpcConfiguration.subnets,networkConfiguration.awsvpcConfiguration.securityGroups,loadBalancers[0].targetGroupArn]'
aws elbv2 describe-target-health --region us-east-2 --target-group-arn $(aws elbv2 describe-target-groups --region us-east-2 --names tower-tg --query 'TargetGroups[0].TargetGroupArn' --output text) --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State]' --output table
```

## Bonus
New task def revision with `DIFFICULTY=1.6` → update service (force new deployment) → blocks move faster. No rebuild.

## Common errors
503 = no healthy targets / target group not attached · exec format error = X86 instead of ARM64 · CannotPull/timeout = wrong subnets or no NAT · unhealthy = default SG instead of snip-ecs-sg

## Cleanup
Service desired 0 → delete service → delete ALB → delete target group. Later: NAT + Elastic IP.
