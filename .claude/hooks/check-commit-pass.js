// Pre-commit hook: 检查通行证文件 .claude/checks/pass
// 从 stdin 读取 hook JSON，如果命令包含 git commit 且无通行证则拒绝

const fs = require('fs');

// 读取 hook 输入 JSON（来自 stdin）
let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => { input += chunk; });
process.stdin.on('end', () => {
    try {
        const data = JSON.parse(input);
        const cmd = data.tool_input && data.tool_input.command || '';

        // 检查命令是否包含 git commit
        if (cmd.indexOf('git commit') !== -1) {
            const passExists = fs.existsSync('.claude/checks/pass');
            if (!passExists) {
                const result = {
                    continue: false,
                    stopReason: '❌ 提交被拒绝\n\n请先运行 gitcommit-agent 执行单元测试和质量检查\n全部通过后会颁发通行证，然后重新提交即可'
                };
                console.log(JSON.stringify(result));
                process.exit(1);
            }
        }
        // 通过：输出空 JSON 或什么都不输出
        process.exit(0);
    } catch (e) {
        // 解析失败，放行
        process.exit(0);
    }
});
