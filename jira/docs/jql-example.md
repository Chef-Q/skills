# 常见的jql 查询


## 获取当前用户处理过的全部客户问题

责任研发  = currentUser()  AND type = 客户BUG ORDER BY OLA截止时间;

## ZHanying 一年处理的问题总数（一般BUG、客户BUG、开测）
project in (REPORT, KERNEL) AND created >= 2025-07-01 AND created <= 2025-09-30 AND issuetype in (一般BUG, 客户BUG, 开发测试任务) AND (开发者 in (Zhanying) OR 评审开发者 in (Zhanying) OR 责任研发 in (Zhanying) OR 确诊人 in (Zhanying)) ORDER BY created DESC, updated DESC 