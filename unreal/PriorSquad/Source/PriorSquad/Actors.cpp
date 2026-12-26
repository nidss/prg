#include "Actors.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InputComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMisc.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Motion.h"
#include "Town.h"
#include "RHI.h"
#include "UnrealClient.h"

AUnit::AUnit()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetRelativeRotation(FRotator(0, -90, 0));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
}

void AUnit::Dress(const FString& Folder, const TArray<FString>& Moves, const TArray<FString>& More, float Scale)
{
	auto Mesh = [](const FString& Path) { const FString Name = Path.RightChop(Path.Find(TEXT("/")) + 1); return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/%s.%s"), *Path, *Name)); };
	auto Skin = [this](USkeletalMeshComponent* C) { for (int32 I = 0; I < C->GetNumMaterials(); I++) if (UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(I)) Skins.Add(M); };
	Body->SetSkeletalMesh(Mesh(Folder + TEXT("/body")));
	Body->SetAnimInstanceClass(UMotion::StaticClass());
	Body->SetRelativeScale3D(FVector(Scale));
	Skin(Body);
	for (const FString& M : More)
	{
		USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(this);
		C->SetupAttachment(Body);
		C->SetSkeletalMesh(Mesh(M));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		C->SetLeaderPoseComponent(Body);
		Skin(C);
	}
	Motion = Cast<UMotion>(Body->GetAnimInstance());
	if (Motion) Motion->Load(Folder, Moves);
	else UE_LOG(LogTemp, Error, TEXT("UNIT %s cannot move"), *Folder);
}

void AUnit::Hurt(float Amount, AUnit* By)
{
	if (Dead()) return;
	Health = FMath::Max(0.f, Health - Amount); Flash = 1; Since = 0;
	if (By) Push = FVector2D(GetActorLocation() - By->GetActorLocation()).GetSafeNormal() * 260;
	if (Motion) { if (Dead()) Motion->Act(TEXT("die"), 1, true); else if (!Motion->Acting()) Motion->Act(TEXT("hit")); }
	if (APlayerController* P = GetWorld()->GetFirstPlayerController()) if (ABoard* Board = Cast<ABoard>(P->GetHUD())) Board->Number(GetActorLocation() + FVector(0, 0, Tall + 25), Amount, By && By->IsPlayerControlled());
}

void AUnit::Turn(const FVector2D& To, float Dt, float Speed)
{
	if (!To.IsNearlyZero()) SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X)), 0), Dt, Speed));
}

void AUnit::Live(float Dt)
{
	Since += Dt; Swing = FMath::Max(0.f, Swing - Dt);
	Flash = FMath::Max(0.f, Flash - Dt * 6);
	for (UMaterialInstanceDynamic* M : Skins) M->SetVectorParameterValue(TEXT("Flash"), FLinearColor(1, .8f, .6f) * Flash * Flash * 1.2f);
	if (Push.SizeSquared() > 100 && Town) { SetActorLocation(Town->Walk(GetActorLocation(), Push * Dt)); Push *= FMath::Exp(-9 * Dt); }
	if (Motion) Motion->Advance(Dt);
}

void ASlime::Hurt(float Amount, AUnit* By)
{
	Super::Hurt(Amount, By);
	Aim = By; Gone = 0;
}

void ASlime::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Town || !Motion) return;
	if (Dead())
	{
		Gone += Dt; Motion->Pace = 0; Live(Dt);
		if (Gone > 1.6f) SetActorHiddenInGame(true);
		if (Gone > 9) { Health = Full; Gone = 0; Aim = nullptr; Motion->Rest(); Put(Home); SetActorHiddenInGame(false); }
		return;
	}
	if (Aim && (Aim->Dead() || FVector::Dist2D(GetActorLocation(), Home) > Range + 2200)) { Aim = nullptr; Goal = Home; bGoing = true; }
	FVector2D Go = FVector2D::ZeroVector;
	float Fast = 130;
	if (Aim)
	{
		const FVector2D To(Aim->GetActorLocation() - GetActorLocation());
		Turn(To, Dt);
		if (!Near(Aim, 165)) { Go = To.GetSafeNormal(); Fast = 260; }
		else if (Swing <= 0) { Swing = 1.7f; Blow = .32f; Motion->Act(TEXT("attack")); }
		if (Blow > 0 && (Blow -= Dt) <= 0 && Near(Aim, 230)) Aim->Hurt(FMath::RoundToFloat(Power * FMath::FRandRange(.8f, 1.2f)), this);
	}
	else if (bGoing)
	{
		const FVector2D To(Goal - GetActorLocation());
		if (To.Size() < 30 || (Wait -= Dt) < -9) { bGoing = false; Wait = FMath::FRandRange(1.f, 5.f); } else { Go = To.GetSafeNormal(); Turn(Go, Dt, 5); }
	}
	else if ((Wait -= Dt) <= 0) { const float A = FMath::FRand() * 2 * PI, R = FMath::FRand() * Range; Goal = Home + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 0); bGoing = !Town->Blocked(Goal.X, Goal.Y); }
	const FVector Was = GetActorLocation();
	if (!Go.IsZero()) SetActorLocation(Town->Walk(Was, Go * Fast * Dt));
	Motion->Pace = FMath::FInterpTo(Motion->Pace, Go.IsZero() ? 0 : Fast, Dt, 8);
	Live(Dt);
}

void AFolk::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Town || !Motion) return;
	const APawn* Hero = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
	const FVector2D To = Hero ? FVector2D(Hero->GetActorLocation() - GetActorLocation()) : FVector2D(1e6, 0);
	FVector2D Go = FVector2D::ZeroVector;
	if (To.Size() < 420) { Turn(To, Dt, 4); bGoing = false; Wait = 3; if (!bGreeted) { bGreeted = true; Motion->Act(TEXT("wave")); } }
	else
	{
		if (To.Size() > 900) bGreeted = false;
		if (bGoing) { const FVector2D Left(Goal - GetActorLocation()); if (Left.Size() < 30) { bGoing = false; Wait = FMath::FRandRange(4.f, 12.f); if (FMath::RandBool()) Motion->Act(TEXT("look")); } else { Go = Left.GetSafeNormal(); Turn(Go, Dt, 4); } }
		else if ((Wait -= Dt) <= 0) { const float A = FMath::FRand() * 2 * PI, R = FMath::FRandRange(.4f, 1.f) * Range; Goal = Home + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 0); bGoing = Town->Free(FVector2D(GetActorLocation()), FVector2D(Goal)); if (!bGoing) Wait = .5f; }
	}
	Speedy = FMath::Vector2DInterpTo(Speedy, Go * 125, Dt, 5);
	if (Speedy.SizeSquared() > 9) SetActorLocation(Town->Walk(GetActorLocation(), Speedy * Dt));
	Motion->Pace = Speedy.Size();
	Live(Dt);
}

AHero::AHero()
{
	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(RootComponent); Eye->SetUsingAbsoluteLocation(true); Eye->SetUsingAbsoluteRotation(true); Eye->SetUsingAbsoluteScale(true);
	Eye->SetFieldOfView(68.6f);
	Spark = CreateDefaultSubobject<UPointLightComponent>(TEXT("Spark"));
	Spark->SetupAttachment(RootComponent); Spark->SetRelativeLocation(FVector(130, 0, 95)); Spark->SetIntensityUnits(ELightUnits::Unitless); Spark->SetIntensity(0); Spark->SetAttenuationRadius(500); Spark->SetCastShadows(false); Spark->SetLightColor(FLinearColor(1, .7f, .35f));
	Health = Full = 110; Power = 12; Tall = 190; Title = TEXT("Swordsman");
	AutoPossessPlayer = EAutoReceiveInput::Disabled;
}

void AHero::BeginPlay()
{
	Super::BeginPlay();
	Dress(TEXT("Hero"), { TEXT("idle"), TEXT("guard"), TEXT("walk"), TEXT("run"), TEXT("attack"), TEXT("attack2"), TEXT("hit"), TEXT("die"), TEXT("spin"), TEXT("cheer") }, {}, 1);
	bAuto = FParse::Param(FCommandLine::Get(), TEXT("Auto"));
}

void AHero::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);
	Input->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &AHero::Press);
	Input->BindKey(EKeys::LeftMouseButton, IE_Released, this, &AHero::Release);
	if (APlayerController* P = Cast<APlayerController>(GetController()))
	{
		P->bShowMouseCursor = true;
		FInputModeGameAndUI Mode; Mode.SetHideCursorDuringCapture(false); Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		P->SetInputMode(Mode);
	}
}

ASlime* AHero::Nearest(float Reach) const
{
	ASlime* Best = nullptr;
	for (TActorIterator<ASlime> I(GetWorld()); I; ++I)
	{
		const float D = FVector::Dist2D(I->GetActorLocation(), GetActorLocation());
		if (!I->Dead() && D < Reach) { Reach = D; Best = *I; }
	}
	return Best;
}

ASlime* AHero::Under(FVector& Ground, bool& bGround) const
{
	const APlayerController* P = Cast<APlayerController>(GetController());
	FVector From, Along;
	bGround = false;
	if (!P || !P->DeprojectMousePositionToWorld(From, Along)) return nullptr;
	bGround = Town->Meet(From, Along, Ground);
	ASlime* Best = nullptr;
	double Close = 1e9;
	for (TActorIterator<ASlime> I(GetWorld()); I; ++I)
	{
		if (I->Dead()) continue;
		const FVector C = I->GetActorLocation() + FVector(0, 0, 45);
		const double T = (C - From) | Along;
		if (T > 0 && T < Close && FVector::Dist(From + Along * T, C) < 90) { Close = T; Best = *I; }
	}
	return Best;
}

void AHero::Press() { bHeld = true; Point(); }

void AHero::Point()
{
	FVector Ground; bool bGround = false;
	if (Dead() || !Town) return;
	if (ASlime* At = Under(Ground, bGround)) { Attack(At); bHeld = false; return; }
	if (bGround) { Goal = Ground; bGoing = true; Aim = nullptr; }
}

void AHero::Hurt(float Amount, AUnit* By)
{
	Super::Hurt(Amount, By);
	Shake = .5f;
	if (!Aim && !bGoing && By) Aim = By;
	if (Dead()) { Aim = nullptr; bGoing = false; }
}

void AHero::Look(float Dt)
{
	if (APlayerController* P = Cast<APlayerController>(GetController()))
	{
		FVector2D M; const bool bRight = P->IsInputKeyDown(EKeys::RightMouseButton);
		if (P->GetMousePosition(M.X, M.Y)) { if (bRight && bTurning) { Yaw += (M.X - Drag.X) * .3; Pitch = FMath::Clamp(Pitch + (M.Y - Drag.Y) * .23, -6., 70.); } Drag = M; bTurning = bRight; }
		if (P->WasInputKeyJustPressed(EKeys::MouseScrollUp)) Far = FMath::Max(260.f, Far * .9f);
		if (P->WasInputKeyJustPressed(EKeys::MouseScrollDown)) Far = FMath::Min(2200.f, Far * 1.1f);
	}
	const FVector At = GetActorLocation();
	Focus = Focus.IsZero() || FVector::Dist(Focus, At) > 1500 ? At : FMath::VInterpTo(Focus, At, Dt, 11);
	Now = FMath::FInterpTo(Now, Far, Dt, 8); Shake = FMath::Max(0.f, Shake - Dt * 2);
	const FRotator R(-Pitch, Yaw - 90, 0);
	const FVector Head = Focus + FVector(0, 0, 150);
	FHitResult Hit;
	FCollisionQueryParams Exact; Exact.bTraceComplex = true;
	const float Room = GetWorld()->LineTraceSingleByChannel(Hit, Head, Head - R.Vector() * (Now + 40), ECC_Camera, Exact) ? FMath::Max(140.f, Hit.Distance - 40) : Now;
	Clear = Room < Clear ? Room : FMath::FInterpTo(Clear, Room, Dt, 4);
	FVector E = Head - R.Vector() * FMath::Min(Now, Clear);
	if (Town) E.Z = FMath::Max(E.Z, Town->Height(E.X, E.Y) + 40.);
	const double T = GetWorld()->GetTimeSeconds();
	Eye->SetWorldLocationAndRotation(E + FVector(FMath::Sin(T * 71), FMath::Sin(T * 83), FMath::Sin(T * 97)) * Shake * Shake * 10, R);
}

FVector2D AHero::Toward(const FVector2D& To, float Dt)
{
	const FVector2D At(GetActorLocation());
	RoadAge += Dt;
	if (Road.IsEmpty() || RoadAge > .7f || FVector2D::Distance(RoadEnd, To) > 120) { Road = Town->Way(At, To); RoadEnd = To; RoadAge = 0; }
	while (Road.Num() > 1 && (FVector2D::Distance(At, Road[0]) < 8 || (FVector2D::Distance(At, Road[0]) < 60 && Town->Free(At, Road[1])))) Road.RemoveAt(0);
	return Road.IsEmpty() ? FVector2D::ZeroVector : (Road[0] - At).GetSafeNormal();
}

void AHero::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Town || !Motion) return;
	if (Dead())
	{
		Motion->Pace = 0; Live(Dt); Look(Dt);
		if ((Down += Dt) > 3) { Down = 0; Health = Full; Motion->Rest(); Put(Town->Start); }
		return;
	}
	if (Since > 5) Health = FMath::Min(Full, Health + Dt * 5);
	if (bHeld && bGoing) Point();
	FVector2D Go = FVector2D::ZeroVector;
	if (const APlayerController* P = Cast<APlayerController>(GetController()))
	{
		auto Key = [P](const FKey& A, const FKey& B) { return P->IsInputKeyDown(A) || P->IsInputKeyDown(B) ? 1.f : 0.f; };
		const FVector2D Steer(Key(EKeys::W, EKeys::Up) - Key(EKeys::S, EKeys::Down), Key(EKeys::D, EKeys::Right) - Key(EKeys::A, EKeys::Left));
		if (!Steer.IsZero()) { Go = Steer.GetSafeNormal().GetRotated(Yaw - 90); bGoing = false; Aim = nullptr; }
		if (P->WasInputKeyJustPressed(EKeys::SpaceBar)) { if (ASlime* At = Nearest(3500)) Attack(At); }
	}
	if (bAuto && !Aim) Attack(Nearest(14000));
	if (Aim && Aim->Dead()) Aim = nullptr;
	if (Aim)
	{
		const FVector2D To(Aim->GetActorLocation() - GetActorLocation());
		if (!Near(Aim, 185)) { if (Blow <= 0) Go = Toward(FVector2D(Aim->GetActorLocation()), Dt); }
		else { Turn(To, Dt, 14); if (Swing <= 0) { Swing = .82f; Blow = .27f; bOther = !bOther; Motion->Act(bOther ? TEXT("attack") : TEXT("attack2"), 1.1f); } }
	}
	else if (bGoing) { const FVector2D To(Goal - GetActorLocation()); if (To.Size() < 25) bGoing = false; else Go = Toward(FVector2D(Goal), Dt) * FMath::Clamp(To.Size() / 90, .35, 1.); }
	if (Blow > 0 && (Blow -= Dt) <= 0 && Aim && Near(Aim, 270))
	{
		Aim->Hurt(FMath::RoundToFloat(Power * FMath::FRandRange(.8f, 1.3f)), this); Spark->SetIntensity(60); Shake = FMath::Max(Shake, .3f);
		if (Aim->Dead()) { Kills++; Aim = nullptr; }
	}
	Spark->SetIntensity(FMath::FInterpTo(Spark->Intensity, 0, Dt, 14));
	Speed = FMath::VInterpTo(Speed, FVector(Go * 560, 0), Dt, 12);
	const FVector Was = GetActorLocation();
	if (Speed.SizeSquared2D() > 25)
	{
		SetActorLocation(Town->Walk(Was, FVector2D(Speed) * Dt));
		if (!Go.IsZero()) Turn(Go, Dt, 11);
		Stuck = FVector::Dist2D(Was, GetActorLocation()) < 20 * Dt ? Stuck + Dt : 0;
		if (Stuck > .5f) { bGoing = false; Stuck = 0; }
	}
	else SetActorLocation(FVector(Was.X, Was.Y, Town->Height(Was.X, Was.Y)));
	Motion->Pace = FMath::FInterpTo(Motion->Pace, Dt > 0 ? FVector::Dist2D(Was, GetActorLocation()) / Dt : 0, Dt, 14);
	Live(Dt); Look(Dt);
}

void ABoard::DrawHUD()
{
	Super::DrawHUD();
	const AHero* Hero = Cast<AHero>(GetOwningPawn());
	if (!Hero || !Canvas) return;
	const float K = Canvas->ClipY / 900;
	auto Bar = [&](const FVector& P, float W, float H, float Part, const FLinearColor& C) { DrawRect(FLinearColor(.02f, .03f, .05f, .75f), P.X - W / 2 - 2 * K, P.Y - 2 * K, W + 4 * K, H + 4 * K); DrawRect(C, P.X - W / 2, P.Y, W * Part, H); };
	auto Text = [&](const FString& T, float X, float Y, float Size, const FLinearColor& C) { float W, H; UFont* F = GEngine->GetLargeFont(); GetTextSize(T, W, H, F, Size); DrawText(T, FLinearColor(0, 0, 0, C.A * .8f), X - W / 2 + 1.5f * K, Y + 1.5f * K, F, Size); DrawText(T, C, X - W / 2, Y, F, Size); };
	for (TActorIterator<ASlime> I(GetWorld()); I; ++I)
	{
		if (I->Dead() || (I->Since > 6 && Hero->Target() != *I)) continue;
		const FVector P = Project(I->GetActorLocation() + FVector(0, 0, I->Tall));
		if (P.Z > 0) { Text(I->Title, P.X, P.Y - 24 * K, .9f * K, FLinearColor(1, .93f, .8f)); Bar(P, 84 * K, 7 * K, I->Health / I->Full, FLinearColor(.85f, .16f, .1f)); }
	}
	for (TActorIterator<AFolk> I(GetWorld()); I; ++I)
	{
		if (FVector::Dist(I->GetActorLocation(), Hero->GetActorLocation()) > 2200) continue;
		const FVector P = Project(I->GetActorLocation() + FVector(0, 0, I->Tall + 12));
		if (P.Z > 0) Text(I->Title, P.X, P.Y - 20 * K, .9f * K, FLinearColor(.8f, .95f, 1));
	}
	const FVector Feet = Project(Hero->GetActorLocation());
	Bar(Feet + FVector(0, 14 * K, 0), 96 * K, 8 * K, Hero->Health / Hero->Full, FLinearColor(.2f, .72f, .16f));
	for (int32 I = Numbers.Num() - 1; I >= 0; I--)
	{
		FNumber& N = Numbers[I];
		if ((N.Age += GetWorld()->GetDeltaSeconds()) > .9f) { Numbers.RemoveAt(I); continue; }
		const FVector P = Project(N.At + FVector(0, 0, N.Age * 70));
		if (P.Z > 0) Text(FString::FromInt(int32(N.Amount)), P.X, P.Y - 20 * K, (N.bMine ? 1.7f : 1.3f) * K, FLinearColor(1, N.bMine ? .85f : .25f, .2f, FMath::Min(1.f, (0.9f - N.Age) * 4)));
	}
	Text(FString::Printf(TEXT("Slimes %d"), Hero->Kills), Canvas->ClipX - 90 * K, 24 * K, 1.2f * K, FLinearColor::White);
}

ARules::ARules()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
	HUDClass = ABoard::StaticClass();
}

void ARules::StartPlay()
{
	Began = FPlatformTime::Seconds();
	Town = GetWorld()->SpawnActor<ATown>();
	Super::StartPlay();
	if (!Town->HasActorBegunPlay()) Town->DispatchBeginPlay();
	AHero* Hero = GetWorld()->SpawnActor<AHero>();
	Hero->Town = Town; Hero->Put(Town->Start); Hero->SetActorRotation(FRotator(0, -90, 0));
	FString Spot, X, Y;   // -At=x,y starts somewhere else
	if (FParse::Value(FCommandLine::Get(), TEXT("At="), Spot, false) && Spot.Split(TEXT(","), &X, &Y)) Hero->Put(FVector(FCString::Atod(*X), FCString::Atod(*Y), Town->Height(FCString::Atod(*X), FCString::Atod(*Y))));
	if (APlayerController* P = GetWorld()->GetFirstPlayerController()) P->Possess(Hero);
	const float Places[][4] = { { -4160, 480, 2000, 8 }, { 4320, 0, 2000, 8 }, { 640, -1440, 960, 2 } };
	for (const auto& Z : Places) for (int32 I = 0; I < Z[3]; I++)
	{
		FVector At = FVector::ZeroVector;
		for (int32 Try = 0; Try < 30; Try++) { const float A = FMath::FRand() * 2 * PI, R = FMath::Sqrt(FMath::FRand()) * Z[2]; At = FVector(Z[0] + FMath::Cos(A) * R, Z[1] + FMath::Sin(A) * R, 0); if (!Town->Blocked(At.X, At.Y)) break; }
		At.Z = Town->Height(At.X, At.Y);
		ASlime* S = GetWorld()->SpawnActor<ASlime>(At, FRotator(0, FMath::FRand() * 360, 0));
		S->Town = Town; S->Home = At; S->Range = Z[2]; S->Title = TEXT("Token Slime  Lv 1");
		S->Dress(TEXT("Slime"), { TEXT("idle"), TEXT("walk"), TEXT("attack"), TEXT("hit"), TEXT("die") }, {}, 1.05f);
		if (S->Motion) { S->Motion->WalkStep = 1.4f; S->Motion->WalkMost = 1.7f; S->Motion->Slowest = .6f; }
		Slimes.Add(S);
	}
	const struct { const TCHAR* Who; float X, Y; } People[] = { { TEXT("Byte"), 784, 3600 }, { TEXT("Sage"), 576, 10160 }, { TEXT("Mira"), 1888, 6816 }, { TEXT("Repo"), -1184, 6880 }, { TEXT("Lin"), 864, -6640 } };
	for (const auto& W : People)
	{
		FVector At(W.X, W.Y, 0);
		for (int32 Try = 0; Try < 40 && Town->Blocked(At.X, At.Y); Try++) { const float A = Try * 2.4f, R = 20 + Try * 6; At = FVector(W.X + FMath::Cos(A) * R, W.Y + FMath::Sin(A) * R, 0); }
		At.Z = Town->Height(At.X, At.Y);
		AFolk* F = GetWorld()->SpawnActor<AFolk>(At, FRotator(0, 90 - FMath::RadiansToDegrees(FMath::Atan2(At.X - Town->Hub.X, At.Y - Town->Hub.Y)), 0));
		F->Town = Town; F->Home = At; F->Title = W.Who; F->Tall = 190;
		F->Dress(W.Who, { TEXT("idle"), TEXT("look"), TEXT("wave"), TEXT("walk") }, {}, 1);
	}
	// what an M4 draws at 60 frames a second
	for (const TCHAR* C : { TEXT("sg.GlobalIlluminationQuality 2"), TEXT("sg.ReflectionQuality 2"), TEXT("sg.ShadowQuality 2"), TEXT("r.ScreenPercentage 67") }) GEngine->Exec(GetWorld(), C);
	FString List;
	FParse::Value(FCommandLine::Get(), TEXT("Shots="), Shots);
	if (FParse::Value(FCommandLine::Get(), TEXT("Bench="), List, false)) List.ParseIntoArray(Bench, TEXT(";"));
	UE_LOG(LogTemp, Display, TEXT("RULES ready, %d slimes, %.1f s"), Slimes.Num(), FPlatformTime::Seconds() - Began);
}

/** -Bench="a 1;b 0": gives each console command a few seconds, one after the other, and tells what a frame costs. */
void ARules::Measure()
{
	const double T = FPlatformTime::Seconds();
	if (Clock < 8) { Since = T; return; }
	if (Step >= 0 && T - Since > 1.2) { Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); Seen++; }
	if (Step >= 0 && T - Since < 3.7) return;
	if (Step >= 0) UE_LOG(LogTemp, Display, TEXT("RULES %5.1f ms a frame, card %5.1f ms: %s"), (T - Since - 1.2) * 1000 / FMath::Max(1, Seen), Gpu / FMath::Max(1, Seen), *Bench[Step]);
	if (++Step >= Bench.Num()) { FPlatformMisc::RequestExit(false); return; }
	GetWorld()->Exec(GetWorld(), *Bench[Step]); GEngine->Exec(GetWorld(), *Bench[Step]);
	Since = T; Gpu = 0; Seen = 0;
}

void ARules::Tick(float Dt)
{
	Super::Tick(Dt);
	Clock += Dt;
	if (Bench.Num()) { Measure(); return; }
	if (Clock > 4) { Frames++; Slowest = FMath::Max(Slowest, Dt); }
	if (Shots.IsEmpty()) return;
	// yaw, pitch, distance, and the place looked at: the views of Setup.Land in the Unity version, then the hero
	const float Views[][5] = { { 0, 20, 1760, 0, 5760 }, { 150, 8, 1280, 0, 4800 }, { 30, 14, 2560, 0, -6400 }, { 90, 12, 1440, 0, -4160 }, { 160, 6, 390, 0, 0 }, { 0, 20, 720, 0, 0 }, { 0, 5, 1500, 0, 3300 }, { 235, 7, 1500, 2600, 4600 }, { 45, 6, 1500, -2600, 4200 }, { 20, 3, 420, 1888, 6816 } };
	AHero* Hero = Cast<AHero>(GetWorld()->GetFirstPlayerController()->GetPawn());
	if (Town->Globe) Town->Globe->SetVisibility(Shot > 2 || !Fixed);   // it hangs right before the first view
	if (Fixed && Hero && Shot > 0)   // the last two follow the hero
	{
		const float* V = Views[FMath::Min((Shot - 1) / 2, int32(UE_ARRAY_COUNT(Views)) - 1)];
		const FRotator R(-V[1], V[0] == 160 ? Hero->GetActorRotation().Yaw + 150 : V[0] - 90, 0);
		if (V[3] == 0 && V[4] == 0) Fixed->SetActorLocationAndRotation(Hero->GetActorLocation() + FVector(0, 0, 95) - R.Vector() * V[2], R);
	}
	if (Clock < Next || !Hero) return;
	if (Shot % 2 == 0)
	{
		if (Shot / 2 >= UE_ARRAY_COUNT(Views))
		{
			UE_LOG(LogTemp, Display, TEXT("RULES %d frames, %.1f ms each, slowest %.0f ms, %d slimes beaten"), Frames, (Clock - 4) * 1000 / Frames, Slowest * 1000, Hero->Kills);
			FPlatformMisc::RequestExit(false);
			return;
		}
		const float* V = Views[Shot / 2];
		const FVector At = V[3] == 0 && V[4] == 0 ? Hero->GetActorLocation() + FVector(0, 0, 95) : FVector(V[3], V[4], Town->Height(V[3], V[4]) + 100);
		const FRotator R(-V[1], V[0] == 160 ? Hero->GetActorRotation().Yaw + 150 : V[0] - 90, 0);
		if (!Fixed) { ACameraActor* C = GetWorld()->SpawnActor<ACameraActor>(); C->GetCameraComponent()->bConstrainAspectRatio = false; Fixed = C; }
		Cast<ACameraActor>(Fixed)->GetCameraComponent()->SetFieldOfView(V[2] < 450 ? 40 : 68.6f);
		Fixed->SetActorLocationAndRotation(At - R.Vector() * V[2], R);
		GetWorld()->GetFirstPlayerController()->SetViewTarget(Fixed);
		Next = Clock + 2.5f;
	}
	else { FScreenshotRequest::RequestScreenshot(Shots / FString::Printf(TEXT("ue%d.png"), Shot / 2), true, false); Next = Clock + .4f; }
	Shot++;
}
