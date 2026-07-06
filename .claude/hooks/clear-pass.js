// Post-push hook: 清理通行证文件 .claude/checks/pass
const fs = require('fs');

let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => { input += chunk; });
process.stdin.on('end', () => {
    try {
        const data = JSON.parse(input);
        const cmd = data.tool_input && data.tool_input.command || '';

        if (cmd.indexOf('git push') !== -1) {
            if (fs.existsSync('.claude/checks/pass')) {
                fs.unlinkSync('.claude/checks/pass');
            }
        }
        process.exit(0);
    } catch (e) {
        process.exit(0);
    }
});
