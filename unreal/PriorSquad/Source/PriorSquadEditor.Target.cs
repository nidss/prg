using UnrealBuildTool;

public class PriorSquadEditorTarget : TargetRules
{
	public PriorSquadEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PriorSquad");
	}
}
