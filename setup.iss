; 满满去水印 - Inno Setup 安装脚本
#define MyAppName "满满去水印"
#define MyAppVersion "1.1"
#define MyAppVerName "满满去水印 v1.1"
#define MyAppPublisher "满满去水印"
#define MyAppExeName "满满去水印.exe"
#define BuildDir "E:\DouyinDownloader\dist\满满去水印"

[Setup]
AppId={{B5D2E7A4-3C19-4F62-8E07-9A6B1C4D5E20}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppVerName}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=E:\DouyinDownloader\installer
OutputBaseFilename=满满去水印_v1.1_安装包
SetupIconFile=E:\DouyinDownloader\app.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardImageFile=compiler:WizModernImage.bmp
WizardSmallImageFile=compiler:WizModernSmallImage.bmp
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppVerName}
DisableDirPage=no
AllowNoIcons=yes
ShowLanguageDialog=no
AppMutex=ManmanDownloaderMutex_v1
CloseApplications=yes
RestartApplications=no
VersionInfoVersion=1.1.0.0
VersionInfoDescription={#MyAppVerName} 安装程序
VersionInfoProductName={#MyAppName}
VersionInfoCompany={#MyAppPublisher}

[Languages]
Name: "chs"; MessagesFile: "compiler:Default.isl"

[Messages]
SetupAppTitle=安装程序
SetupWindowTitle=安装 - %1
UninstallAppTitle=卸载
UninstallAppFullTitle=卸载 %1
InformationTitle=提示
ConfirmTitle=确认
ErrorTitle=错误
ButtonBack=< 上一步(&B)
ButtonNext=下一步(&N) >
ButtonInstall=安装(&I)
ButtonFinish=完成(&F)
ButtonCancel=取消
ButtonYes=是(&Y)
ButtonYesToAll=全是(&A)
ButtonNo=否(&N)
ButtonNoToAll=全否(&O)
ButtonOK=确定
ButtonBrowse=浏览(&B)...
ButtonNewFolder=新建文件夹(&M)
WelcomeLabel1=欢迎使用 [name] 安装向导
WelcomeLabel2=这个向导将引导你在电脑上安装 [name/ver]。%n%n建议关闭其他应用程序后再继续。
WizardSelectDir=选择目标位置
SelectDirDesc=你想把 [name] 安装到哪里？
SelectDirLabel3=安装程序将把 [name] 安装到下面的文件夹。
SelectDirBrowseLabel=点击「下一步」继续。如果要选择其他文件夹，点击「浏览」。
SelectDirNeedAdmin=安装到该文件夹需要管理员权限。
DiskSpaceMBLabel=至少需要 [mb] MB 的可用磁盘空间。
WizardSelectTasks=选择附加任务
SelectTasksDesc=你希望安装程序执行哪些附加任务？
SelectTasksLabel2=请选择你想在安装 [name] 时执行的附加任务，然后点击「下一步」。
WizardReady=准备安装
ReadyLabel1=安装程序现在已经准备好在你的电脑上安装 [name]。
ReadyLabel2a=点击「安装」开始安装，或者点击「上一步」检查或更改设置。
ReadyLabel2b=点击「安装」开始安装。
WizardInstalling=正在安装
InstallingLabel=正在安装 [name]，请稍候……
FinishedHeadingLabel=[name] 安装完成
FinishedLabelNoIcons=[name] 已成功安装到你的电脑上。
FinishedLabel=[name] 已成功安装到你的电脑上。%n%n可以用「开始」菜单或桌面上的图标启动它。
ClickFinish=点击「完成」退出安装程序。
FinishedRestartLabel=要重启电脑以完成 [name] 的安装吗？
FinishedRestartNote1=在重启之前，点击「完成」。
StatusExtractFiles=正在解压文件……
StatusCreateIcons=正在创建快捷方式……
StatusCreateUninstFiles=正在创建卸载程序……
StatusRegisterFiles=正在注册文件……
StatusSavingUninstall=正在保存卸载信息……
StatusRunProgram=正在完成安装……
StatusRollback=正在回滚更改……
StatusUninstalling=正在卸载，请稍候……
ExtractLabel=正在解压 [name]……
ExtractLabel1=正在解压 [name]……
ExtractLabel2=正在解压 [name] …… 已完成 %1%%
ExtractLabel3=正在解压 [name] …… 已完成 %1%%，正在处理 %2
ExtractLabel4=正在解压 [name] …… 已完成 %1%%，正在处理 %2，共 %3？
ExtractLabel5=正在解压 [name] …… 已完成 %1%%，正在处理 %2，共 %3%%
ConfirmUninstall=确定要完全移除 [name] 及其所有组件吗？
UninstalledAll=[name] 已成功从你的电脑上移除。
UninstalledMost=[name] 卸载完成。%n%n有部分项目需要你手动删除。
UninstalledAndNeedsRestart=要完成 [name] 的卸载，必须重启电脑。%n%n现在重启吗？
UninstallStatusLabel=正在从你的电脑上移除 [name]，请稍候……
UninstallProgressLabel=正在移除 [name]，请稍候……
UninstallNotFound=文件 "%1" 不存在，无法卸载。
UninstallOpenError=文件 "%1" 无法打开，无法卸载。
UninstallUnsupportedVer=无法识别卸载日志文件 "%1" 的格式，无法卸载。
UninstallUnknownEntry=卸载日志中有一项无法识别 (%1)。
UninstallAppRunningError=无法卸载，因为 [name] 正在运行。%n%n请先关闭它，然后点击「重试」，或者点击「取消」退出。
ConfirmDeleteSharedFileTitle=删除共享文件？
ConfirmDeleteSharedFile2=系统提示以下共享文件已不再被其他程序使用。要删除它们吗？%n%n如果删除这些文件，而其他程序仍在使用它们，那些程序可能会出错。如果拿不准，请选择「否」。保留这些文件不会对你的电脑造成损害。
SharedFileNameLabel=文件名：
SharedFileLocationLabel=位置：
BrowseDialogTitle=浏览文件夹
BrowseDialogLabel=选择一个文件夹，然后点击「确定」。
ExistingFileReadOnly=要写入的文件%n%n%1%n%n是一个只读文件，而且无法被替换。%n%n点击「重试」再试一次，或者点击「取消」退出安装。
ExistingFileNewer2=要写入的文件%n%n%1%n%n比安装程序提供的版本更新。%n%n建议保留该文件。%n%n点击「是」保留这个文件，点击「否」用安装程序提供的旧文件替换它。
ErrorChangingAttr=安装程序在尝试更改以下文件的属性时出错：%n%n%1%n%n如果另一个程序正在使用该文件，请关闭它，然后点击「重试」。
ErrorCreatingTemp=安装程序试图在目标文件夹中创建文件时出错：%n%n%1%n%n点击「重试」再试一次，或者点击「取消」退出。
ErrorReadingSource=读取文件时出错：%n%n%1%n%n点击「重试」再试一次，或者点击「取消」退出。
ErrorCopying=复制文件时出错：%n%n%1%n%n点击「重试」再试一次，或者点击「取消」退出。
ErrorRenamingTemp=安装程序试图重命名目标文件夹中的文件时出错：%n%n%1%n%n点击「重试」再试一次，或者点击「取消」退出。
ErrorRegisterServer=无法注册 DLL/OCX：%1
ErrorRegOpenKey=写入注册表项时出错：%n%n%1\%2
ErrorRegCreateKey=创建注册表项时出错：%n%n%1\%2
ErrorRegWriteKey=写入注册表项时出错：%n%n%1\%2
ErrorIniEntry=向 INI 文件 "%1" 写入内容时出错。
CreateDirError=无法创建文件夹：%n%n%1
CouldNotCreateFolder=无法创建文件夹：%n%n%1
DirExistsError=无法创建下面的文件夹：%n%n%1%n%n可能存在同名文件。
FileIsReadOnly=安装程序无法覆盖只读文件：%n%n%1%n%n请先清除该文件的只读属性，然后点击「重试」，或者点击「取消」退出安装。
CannotCreateShellLink=无法创建快捷方式：%n%n%1
FolderNameTooLong=无法在下面的路径中创建文件夹：%n%n%1%n%n该名称为空或路径过长。
InvalidPath=指定的路径无效。
InvalidPathInsideApp=指定的路径不能是程序安装目录或其子目录。
NeedRestart=要完成安装，必须重启电脑。%n%n现在重启吗？
NoUninstallScript=要移除此安装，请用「设置 → 应用」卸载。
NotOnThisPlatform=本程序只能在 Windows 上运行。
AppRunningError=无法安装，因为 [name] 正在运行。%n%n请先关闭它，然后点击「重试」，或者点击「取消」退出。

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"; Flags: checkedonce

[Files]
Source: "{#BuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; IconIndex: 0; Comment: "{#MyAppVerName}"
Name: "{group}\使用说明"; Filename: "{app}\使用说明.txt"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; IconIndex: 0; Comment: "{#MyAppVerName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即运行 {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: dirifempty; Name: "{app}"
