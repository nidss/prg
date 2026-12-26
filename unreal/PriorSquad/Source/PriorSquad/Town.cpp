#include "Town.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

// The land: 461 by 565 heights, one every half metre, in five-hundredths of a metre; and all of it 1.6 times as large, for people of 1.8 m
static constexpr double Wide = 1.6;
static constexpr int32 LandW = 461, LandH = 565;
static constexpr double LandX = -11500 * Wide, LandY = -16000 * Wide, LandStep = 50 * Wide;

template <class T> static T* Part(AActor* Owner, USceneComponent* To)
{
	T* C = NewObject<T>(Owner);
	C->SetupAttachment(To);
	C->SetMobility(EComponentMobility::Movable);
	return C;
}

ATown::ATown()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = Base = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
}

float ATown::Height(double X, double Y) const
{
	if (High.Num() < LandW * LandH) return 0;
	const double U = FMath::Clamp((X - LandX) / LandStep, 0., LandW - 1.001), V = FMath::Clamp((Y - LandY) / LandStep, 0., LandH - 1.001);
	const int32 I = int32(U), J = int32(V);
	auto At = [&](int32 A, int32 B) { return High[B * LandW + A] * .2 * Wide; };
	return float(FMath::Lerp(FMath::Lerp(At(I, J), At(I + 1, J), U - I), FMath::Lerp(At(I, J + 1), At(I + 1, J + 1), U - I), V - J));
}

bool ATown::Blocked(double X, double Y) const
{
	const int32 I = FMath::FloorToInt32((X + GridX) / Cell), J = FMath::FloorToInt32((Y - GridY) / Cell);
	return I < 0 || J < 0 || I >= GridW || J >= GridH || Solid[J * GridW + I] != 0;
}

FVector ATown::Walk(const FVector& From, const FVector2D& Step) const
{
	FVector To = From;
	const bool Inside = Blocked(From.X, From.Y);
	if (Inside || !Blocked(From.X + Step.X, From.Y + Step.Y)) { To.X += Step.X; To.Y += Step.Y; }
	else if (!Blocked(From.X + Step.X, From.Y)) To.X += Step.X;
	else if (!Blocked(From.X, From.Y + Step.Y)) To.Y += Step.Y;
	To.Z = Height(To.X, To.Y);
	return To;
}

bool ATown::Free(const FVector2D& From, const FVector2D& To) const
{
	const int32 N = FMath::CeilToInt32((To - From).Size() / 20);
	for (int32 I = 1; I <= N; I++) { const FVector2D P = FMath::Lerp(From, To, double(I) / N); if (Blocked(P.X, P.Y)) return false; }
	return true;
}

TArray<FVector2D> ATown::Way(const FVector2D& From, const FVector2D& To) const
{
	if (Free(From, To)) return { To };
	auto Cut = [this](const FVector2D& P) { return FIntPoint(FMath::Clamp(FMath::FloorToInt32((P.X + GridX) / Cell), 0, GridW - 1), FMath::Clamp(FMath::FloorToInt32((P.Y - GridY) / Cell), 0, GridH - 1)); };
	auto Mid = [this](int32 K) { return FVector2D((K % GridW + .5) * Cell - GridX, (K / GridW + .5) * Cell + GridY); };
	const FIntPoint A = Cut(From), B = Cut(To);
	const int32 First = A.Y * GridW + A.X, Last = B.Y * GridW + B.X;
	auto Left = [&](int32 K) { const float U = FMath::Abs(K % GridW - B.X), V = FMath::Abs(K / GridW - B.Y); return FMath::Max(U, V) + .414f * FMath::Min(U, V); };
	TArray<float> Cost; Cost.Init(1e9f, GridW * GridH);
	TArray<int32> Came; Came.Init(-1, GridW * GridH);
	struct FNode { float F; int32 K; bool operator<(const FNode& O) const { return F < O.F; } };
	TArray<FNode> Open;
	Cost[First] = 0; Open.HeapPush({ Left(First), First });
	int32 Best = First;
	while (Open.Num())
	{
		FNode N; Open.HeapPop(N, EAllowShrinking::No);
		if (Left(N.K) < Left(Best)) Best = N.K;
		if (N.K == Last) break;
		if (N.F > Cost[N.K] + Left(N.K) + .01f) continue;
		const int32 X = N.K % GridW, Y = N.K / GridW;
		for (int32 V = -1; V <= 1; V++) for (int32 U = -1; U <= 1; U++)
		{
			const int32 I = X + U, J = Y + V;
			if ((!U && !V) || I < 0 || J < 0 || I >= GridW || J >= GridH || Solid[J * GridW + I] || (U && V && (Solid[Y * GridW + I] || Solid[J * GridW + X]))) continue;
			const float C = Cost[N.K] + (U && V ? 1.414f : 1);
			if (C < Cost[J * GridW + I] - .001f) { Cost[J * GridW + I] = C; Came[J * GridW + I] = N.K; Open.HeapPush({ C + Left(J * GridW + I), J * GridW + I }); }
		}
	}
	TArray<FVector2D> Cells, Out;
	for (int32 K = Best; K >= 0; K = Came[K]) Cells.Insert(Mid(K), 0);
	if (Best == Last) Cells.Add(To);
	// keep only the corners
	FVector2D At = From;
	for (int32 I = 1; I < Cells.Num(); I++) if (!Free(At, Cells[I])) { At = Cells[I - 1]; Out.Add(At); }
	if (Cells.Num()) Out.Add(Cells.Last());
	return Out;
}

bool ATown::Meet(const FVector& From, const FVector& Along, FVector& At) const
{
	for (double T = 100, Before = 0; T < 20000; Before = T, T += 25 + T * .01)
	{
		if ((From + Along * T).Z > Height((From + Along * T).X, (From + Along * T).Y)) continue;
		double Lo = Before, Hi = T;
		for (int32 I = 0; I < 12; I++) { const double M = (Lo + Hi) / 2; const FVector P = From + Along * M; (P.Z > Height(P.X, P.Y) ? Lo : Hi) = M; }
		At = From + Along * Hi;
		return true;
	}
	return false;
}

// A browser has no Nanite: there the many plants go in groups that are skipped when out of sight, and end nearer.
#if PLATFORM_WASM
using FMany = UHierarchicalInstancedStaticMeshComponent;
static constexpr bool Web = true;
#else
using FMany = UInstancedStaticMeshComponent;
static constexpr bool Web = false;
#endif

void ATown::Stand(const FString& Name, const TArray<FTransform>& Where)
{
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Town/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	const bool Wild = !Mesh;
	if (Wild) Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Nature/%s.%s"), *Name, *Name));
	if (!Mesh) { UE_LOG(LogTemp, Error, TEXT("TOWN no model %s"), *Name); return; }
	FMany* C = Part<FMany>(this, Base);
	C->SetStaticMesh(Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Wild) C->WorldPositionOffsetDisableDistance = 5000;
	const FVector Half = Mesh->GetBounds().BoxExtent;
	if (!Wild && Half.Z > 120 && FMath::Max(Half.X, Half.Y) > 120) { C->SetCollisionEnabled(ECollisionEnabled::QueryOnly); C->SetCollisionResponseToAllChannels(ECR_Ignore); C->SetCollisionResponseToChannel(ECC_Camera, ECR_Block); } // walls hold the camera back
	const bool Small = Name.StartsWith(TEXT("grass")) || Name.StartsWith(TEXT("flower")) || Name.StartsWith(TEXT("pebble")) || Name.StartsWith(TEXT("clover")) || Name == TEXT("fern") || Name == TEXT("plant") || Name == TEXT("mushroom");
	if (Small) { C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->SetVisibleInRayTracing(false); C->SetCullDistances(Web ? 3500 : 6500, Web ? 5500 : 10500); C->WorldPositionOffsetDisableDistance = 2600; }
	C->AddInstances(Where, false, true);
	C->RegisterComponent();
}

void ATown::BeginPlay()
{
	Super::BeginPlay();
	const FString Data = FPaths::ProjectContentDir() / TEXT("Data/golang");
	TArray<uint8> Raw;
	FString Text;
	TSharedPtr<FJsonObject> Plan;
	if (!FFileHelper::LoadFileToArray(Raw, *(Data + TEXT("-height.bytes"))) || !FFileHelper::LoadFileToArray(Solid, *(Data + TEXT("-solid.bytes"))) || !FFileHelper::LoadFileToString(Text, *(Data + TEXT(".json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)) { UE_LOG(LogTemp, Error, TEXT("TOWN no data in %s"), *Data); return; }
	High.SetNumUninitialized(Raw.Num() / 2);
	FMemory::Memcpy(High.GetData(), Raw.GetData(), High.Num() * 2);
	const TArray<TSharedPtr<FJsonValue>>& Grid = Plan->GetArrayField(TEXT("grid"));
	GridX = Grid[0]->AsNumber() * 100; GridY = Grid[1]->AsNumber() * 100; Cell = Grid[2]->AsNumber() * 100; GridW = int32(Grid[3]->AsNumber()); GridH = int32(Grid[4]->AsNumber());
	auto Spot = [&](const TCHAR* Name) { const TArray<TSharedPtr<FJsonValue>>& A = Plan->GetArrayField(Name); return FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()); };
	Start = Spot(TEXT("start")); Hub = Spot(TEXT("hub"));

	int32 All = 0;
	for (const auto& Kind : Plan->GetObjectField(TEXT("things"))->Values)
	{
		TArray<FTransform> Where;
		for (const TSharedPtr<FJsonValue>& Row : Kind.Value->AsArray())
		{
			const TArray<TSharedPtr<FJsonValue>>& A = Row->AsArray();
			Where.Emplace(FRotator(0, A[3]->AsNumber(), 0), FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()), FVector(A[4]->AsNumber(), A[5]->AsNumber(), A[6]->AsNumber()));
		}
		All += Where.Num();
		Stand(FString(Kind.Key), Where);
	}
	int32 Pieces = 0;
	for (int32 J = 0; J < 13; J++) for (int32 I = 0; I < 11; I++)
	{
		const FString Name = FString::Printf(TEXT("ground_%d_%d"), I, J);
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Land/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Mesh) continue;
		UStaticMeshComponent* C = Part<UStaticMeshComponent>(this, Base);
		C->SetStaticMesh(Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->RegisterComponent(); Pieces++;
	}
	UStaticMeshComponent* Water = Part<UStaticMeshComponent>(this, Base);
	Water->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
	Water->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/Water.Water")));
	Water->SetRelativeLocation(FVector(0, -1900 * Wide, Plan->GetNumberField(TEXT("water")))); Water->SetRelativeScale3D(FVector(230 * Wide, 282 * Wide, 1));
	Water->SetCollisionEnabled(ECollisionEnabled::NoCollision); Water->SetCastShadow(false); Water->RegisterComponent();

	// what moves: the globe over the plaza and six flyers
	auto Alone = [&](const TCHAR* Name) { UStaticMeshComponent* C = Part<UStaticMeshComponent>(this, Base); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Town/%s.%s"), Name, Name))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->RegisterComponent(); return C; };
	Globe = Alone(TEXT("spin")); Globe->SetWorldLocation(Hub + FVector(0, 0, 340 * Wide));
	for (int32 I = 0; I < 6; I++) Flyers.Add(Alone(TEXT("flyer")));
	Sky();
	UE_LOG(LogTemp, Display, TEXT("TOWN %d things, %d pieces of ground, start %s"), All, Pieces, *Start.ToString());
}

void ATown::Sky()
{
	UDirectionalLightComponent* Sun = Part<UDirectionalLightComponent>(this, Base);
	Sun->SetWorldRotation(FRotator(-40, -124, 0));
	Sun->SetIntensity(9); Sun->SetLightColor(FLinearColor(1, .93f, .82f)); Sun->SetAtmosphereSunLight(true); Sun->LightSourceAngle = 1.2f; Sun->DynamicShadowDistanceMovableLight = Web ? 9000 : 22000;
	Sun->RegisterComponent();
	Part<USkyAtmosphereComponent>(this, Base)->RegisterComponent();
	USkyLightComponent* Fill = Part<USkyLightComponent>(this, Base);
	Fill->SetRealTimeCaptureEnabled(true); Fill->SetIntensity(.9f); Fill->bLowerHemisphereIsBlack = false; Fill->RegisterComponent();
	UStaticMeshComponent* Dome = Part<UStaticMeshComponent>(this, Base);
	Dome->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Dome->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/Sky.Sky")));
	Dome->SetRelativeScale3D(FVector(12000)); Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision); Dome->SetCastShadow(false); Dome->bAffectDistanceFieldLighting = false; Dome->SetVisibleInRayTracing(false);
	Dome->RegisterComponent();
	UExponentialHeightFogComponent* Haze = Part<UExponentialHeightFogComponent>(this, Base);
	Haze->SetFogDensity(.012f); Haze->SetFogHeightFalloff(.12f); Haze->SetStartDistance(1500); Haze->SetFogMaxOpacity(.75f); Haze->RegisterComponent();

	UPostProcessComponent* Look = Part<UPostProcessComponent>(this, Base);
	Look->bUnbound = true;
	FPostProcessSettings& S = Look->Settings;
	S.bOverride_AutoExposureMethod = true; S.AutoExposureMethod = AEM_Manual;
	S.bOverride_AutoExposureApplyPhysicalCameraExposure = true; S.AutoExposureApplyPhysicalCameraExposure = false;
	S.bOverride_AutoExposureBias = true; S.AutoExposureBias = 0;
	S.bOverride_BloomIntensity = true; S.BloomIntensity = .5f;
	S.bOverride_VignetteIntensity = true; S.VignetteIntensity = .3f;
	S.bOverride_ColorSaturation = true; S.ColorSaturation = FVector4(.97, .97, .97, 1);
	S.bOverride_AmbientOcclusionIntensity = true; S.AmbientOcclusionIntensity = .6f;
	Look->RegisterComponent();
}

void ATown::Tick(float Dt)
{
	Super::Tick(Dt);
	const double T = GetWorld()->GetTimeSeconds();
	if (Globe) Globe->SetWorldRotation(FRotator(0, T * 20, 0));
	for (int32 I = 0; I < Flyers.Num(); I++)
	{
		const double A = T * .12 + I * 1.05, R = 1700 + I * 300;
		Flyers[I]->SetWorldLocationAndRotation(Hub + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 1500 + I * 110 + FMath::Sin(T + I) * 40), FRotator(0, FMath::RadiansToDegrees(A) + 180, 0));
	}
}
